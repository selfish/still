// node --test challenge.cjs with the README's Node-RED dependencies.
const test = require('node:test');
const assert = require('node:assert/strict');
const wait = require('node:timers/promises').setTimeout;
const helper = require('node-red-node-test-helper');
const fn = require('@node-red/nodes/core/function/10-function.js');
const { makeFlow, scenario } = require('./rehearsal/engine.js');
helper.init(require.resolve('node-red'));

// Ordinary Function node, fixed order. Output is a label or null, not a clock command.
const ordinary = `
const i = ['signal/1','signal/2','signal/3'].indexOf(msg.topic);
if (i < 0 || msg.retain || typeof msg.payload !== 'boolean') return;
const end = context.get('end') || [0,0,0];
const now = Date.now();
if (msg.payload && end[i] > now) return;
end[i] = msg.payload ? now + [5000,3000,1000][i] : 0;
context.set('end', end);
function show() {
  const deadlines = context.get('end');
  const t = Date.now();
  const j = [1,0,2].find(k => deadlines[k] > t);
  node.send({payload: ['WASHED','DOOR','RAIN'][j] || null});
}
show();
if (msg.payload) setTimeout(show, end[i] - now);`;

test('kitchen: one fixed Function versus the exported Function', async t => {
  const rows = [['WASHED',0,5,2], ['DOOR',1,3,5], ['RAIN',2,1,1]];
  const still = makeFlow(scenario(rows), 'demo').find(n => n.id === 'still_pick');
  const plain = { ...still, id:'plain', name:'Fixed', func:ordinary, initialize:'', wires:[['labels']] };
  t.after(() => helper.unload());
  await helper.load(fn, [plain, still, ...['labels','still_out'].map(id => ({id,type:'helper',z:still.z}))]);
  let fixed = null, command = null, until = 0;
  helper.getNode('labels').on('input', m => { fixed = m.payload; });
  helper.getNode('still_out').on('input', m => {
    command = m.payload && JSON.parse(m.payload);
    until = command ? Date.now() + command.durationMs : 0;
  });
  const start = Date.now();
  async function probe(ms, label, expected, i, payload=true, retain=false) {
    await wait(Math.max(0,start+ms-Date.now()));
    if (i) for (const id of ['plain', still.id])
      helper.getNode(id).receive({topic:`signal/${i}`,payload,retain});
    await wait(100);
    const pair = [fixed, until > Date.now() ? command.text : null];
    console.log(ms, label, ...pair);
    assert.deepEqual(pair, expected.split('/').map(s => s === '-' ? null : s));
  }
  await probe(0,'laundry','WASHED/WASHED',1);
  await probe(500,'interrupt','DOOR/DOOR',2);
  await probe(1000,'rain','DOOR/DOOR',3);
  await probe(1500,'duplicate laundry','DOOR/DOOR',1);
  await probe(2500,'answer after rain expired','WASHED/WASHED',2,false);
  await probe(3000,'retained door','WASHED/WASHED',2,true,true);
  await probe(5500,'original deadline passed','-/WASHED');
  await probe(6800,'both idle','-/-');
  await probe(7100,'late unmarked door','DOOR/DOOR',2);
  await probe(7400,'rain behind door','DOOR/DOOR',3);
  await probe(8800,'clear after rain expired','-/-',2,false);
});
