// Runtime integration check: run test_rehearsal.py first. See README for test dependencies.
const test = require("node:test");
const assert = require("node:assert/strict");
const wait = require("node:timers/promises").setTimeout;
const helper = require("node-red-node-test-helper");
const functionNode = require("@node-red/nodes/core/function/10-function.js");
const injectNode = require("@node-red/nodes/core/common/20-inject.js");
helper.init(require.resolve("node-red"));

test("exported Node-RED flow interrupts, resumes, suppresses retained input, clears", async (t) => {
  const flow = require("./.evidence/rehearsal-flow.json");
  // Only substitute an assertion sink for Debug. Run the exported Inject and Function nodes.
  flow[flow.length - 1] = {
    id: "still_out",
    z: "still_preview",
    type: "helper",
  };
  t.after(async () => {
    await helper.unload();
  });
  await helper.load([functionNode, injectNode], flow);
  const messages = [];
  helper.getNode("still_out").on("input", (m) => messages.push(m));
  const press = (i) => helper.getNode("still_in_" + i).receive({});
  const input = (topic, payload, retain = false) =>
    helper.getNode("still_pick").receive({ topic, payload, retain });
  press(0);
  await wait(120);
  input("signal/2", true, true);
  input("signal/2", "true");
  await wait(60);
  assert.equal(messages.length, 1);
  press(1);
  await wait(120);
  press(2);
  await wait(1090);
  const bodies = messages.map((m) => JSON.parse(m.payload));
  assert.deepEqual(
    bodies.map((p) => p.text),
    ["WASHED", "DOOR", "WASHED"],
  );
  assert.ok(bodies[2].durationMs > 0 && bodies[2].durationMs < 3100);
  assert.ok(bodies.every((p) => !p.stack && p.name === "still"));
  assert.ok(
    messages.every((m) => m.topic === "demo/cmd/notify" && m.retain === false),
  );
  input("signal/3", false);
  input("signal/1", false);
  await wait(100);
  assert.equal(messages.at(-1).topic, "demo/cmd/notify/dismiss/still");
  console.log(
    bodies.map((m) => [m.text, m.durationMs]),
    messages.at(-1).topic,
  );
  messages.length = 0;
  for (const id of [
    "in_0",
    "quiet_0",
    "in_2",
    "clear_2",
    "in_1",
    "clear_1",
    "quiet_1",
  ]) {
    helper.getNode("still_" + id).receive({});
    await wait(70);
  }
  const dismiss = "demo/cmd/notify/dismiss/still";
  assert.deepEqual(
    messages.map((m) => (m.payload ? JSON.parse(m.payload).text : m.topic)),
    ["WASHED", dismiss, "DOOR", dismiss, "WASHED"],
  );
  assert.ok(JSON.parse(messages.at(-1).payload).durationMs < 3800);
});

test("generated Function matches every second of Quiet desk, including a hidden expiry", () => {
  const { scenario, compare, makeFlow } = require("./rehearsal/engine.js");
  const events = scenario([
    ["BUILD", 0, 24, 2],
    ["MEET", 4, 8, 4],
    ["CALL", 8, 4, 5, 10],
    ["TESTS", 15, 8, 3],
  ]);
  const { tracks, end } = compare(events, [3, 14]);
  const run = new Function(
    "msg",
    "node",
    "context",
    "Date",
    "setTimeout",
    makeFlow(events, "demo").at(-2).func,
  );
  let shown = null,
    until = 0,
    now = 0;
  const context = new Map(),
    timers = [];
  const node = {
    send(m) {
      const body = m.payload && JSON.parse(m.payload);
      shown = body.text || null;
      until = now + (body.durationMs || 0);
    },
  };
  function input(topic, payload) {
    run({ topic, payload }, node, context, { now: () => now }, (fn, delay) =>
      timers.push({ fn, at: now + delay }),
    );
  }
  for (let t = 0; t <= end; t++) {
    now = t * 1000;
    if (now >= until) shown = null;
    for (const timer of timers) if (timer.at === now) timer.fn();
    if (t === 3 || t === 14) input("quiet", t === 3);
    for (const e of events)
      if (e.at === t || e.clear === t)
        input("signal/" + (e.seq + 1), e.at === t);
    const winner = tracks[2].find((b) => b.start <= t && t < b.end);
    assert.equal(shown, winner?.text ?? null, `at ${t}s`);
    if (winner) assert.equal(until, winner.until * 1000);
  }
});
