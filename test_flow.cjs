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
});
