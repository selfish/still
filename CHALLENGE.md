# Can one ordinary automation beat Still?

**Yes, for a fixed kitchen rule.** Keep three deadlines and show the first live item in door → laundry → rain order. One Node-RED Function brings back the laundry after you answer the door. It even wins if repeated inputs are accidental. The [interactive comparison](https://still.nit.ai/) shows two deliberately simple defaults, not the limits of other tools.

## Decision

**Narrow. Keep the browser rehearsal; stop short of a product build.** For a fixed order, use the Node-RED rule below. Both rules recover laundry after an acknowledgement. The short rule also avoids extending the original deadline on a duplicate. Neither detects an unmarked stale event.

What rehearsal adds is a way to inspect a near miss. [Try TEA UP in Studio](https://still.nit.ai/playground.html?studio) → **Rehearse this signal** → **Next change**. Answering at 10s restores tea. Change its lifetime to 10s and answering at that same instant is too late. Share the scene to explain the difference. [Quiet desk](https://still.nit.ai/rehearsal/#desk) shows a reminder expiring without ever appearing.

**Demand is unknown.** The reports below describe real problems, some already solved. As of 29 December 2026, [Still’s issue history](https://github.com/selfish/still/issues?q=is%3Aissue) had no outside cases. We don't know how many people saw the prototype. Browser tests check controls, not whether newcomers understand them. The [five clock samples](story/desk.json) check pixels, not demand.

**Stop rule:** no further feature work on demo evidence alone. Reconsider only if at least three independent users supply reproducible overlaps and at least two show a missed deadline or wrong winner that rehearsal helped them catch in their existing setup. If short rules explain the cases just as well, stop there. Even passing that bar calls for a separate build decision.

## Pick a tool by the job

Documentation checked 29 December 2026. Only the Node-RED comparison below was executed here.

- **One HA installation:** [native automation modes](https://www.home-assistant.io/docs/automation/modes/) handle overlap, including restart and ordered runs. [Conditional actions](https://www.home-assistant.io/docs/scripts/) can select a winner from current states. A queued run alone doesn't recheck whether the message is useful.
- **One NG clock:** [AWTRIX NG payloads](https://blueforcer.github.io/awtrix-ng/esp32/reference/payload/) support stacking and replacement. [Berry scripts](https://github.com/Blueforcer/awtrix-ng#readme) can run on the clock and keep state across restarts. No external policy engine required.
- **An HA sensor on NG:** start with [HA Awtrix Studio](https://github.com/3615nulsi/ha-awtrix-studio#readme). It previews messages, supports a delay between triggers, queuing, and named dismissal on state exit. Its notification feature requires NG, unlike its apps.
- **Household delivery:** [Ticker](https://github.com/analytix-energy-solutions/ticker#readme) offers subscriptions, conditional queues, actions and history including expired items. Pick this over a clock simulator for recipient preferences.
- **HA package routing:** [EvisHomeLab’s smart_notifications](https://www.evishome.com/smart-home/packages/smart_notifications/) documents subscriptions, presence checks and speaker quiet mode. The separate [smart_notifications integration](https://github.com/YentlFrickx/smart_notifications) returned 404; we couldn't verify its current capabilities.
- **Custom overlap rules:** [Node-RED Functions](https://nodered.org/docs/user-guide/writing-functions) have local state and timers. If the order rarely changes, keep the short rule. Still’s narrower bet is that seeing the consequences of an edit and sharing a timeline saves debugging time.

## What people actually reported

[Studio #30](https://github.com/3615nulsi/ha-awtrix-studio/issues/30) asked for interrupting alerts that disappear when their source clears. That's now documented functionality. [Studio #48](https://github.com/3615nulsi/ha-awtrix-studio/issues/48) describes trouble updating countdowns; an app worked instead. Neither calls for another editor.

[Ticker #74](https://github.com/analytix-energy-solutions/ticker/issues/74) describes queued information outliving the condition behind it. [Ticker #69](https://github.com/analytix-energy-solutions/ticker/issues/69) reports duplicate delivery through shared devices. These are reports, not reproduced bugs. Recipient duplication isn't the repeated input below. They show why timing matters, not demand for Still.

## Beat this trace

Use Node 22 from the checkout. [The test](challenge.cjs) loads both real Function nodes into the Node-RED test runtime. No broker, HA, device or outgoing notification. The fixed function outputs labels; the [generated one](rehearsal/engine.js) outputs commands. We compare the active label 100 ms after each step, counting a command as idle after its requested duration. This tests decisions, not delivery.

```sh
repo="$PWD"
fixture=$(mktemp -d)
(cd "$fixture" && npm install --ignore-scripts --no-fund --no-audit node-red@5.0.12 node-red-node-test-helper@0.3.5 && NODE_PATH="$PWD/node_modules" node --test "$repo/challenge.cjs")
```

Shortened kitchen timings, in seconds. Acknowledgement here means a source sends false, not that a person saw an alert.

| Time | Input or check | Fixed | Still export |
| ---: | --- | --- | --- |
| 0 | Laundry, 5 s | WASHED | WASHED |
| 0.5 | Door, 3 s | DOOR | DOOR |
| 1 | Rain, 1 s | DOOR | DOOR |
| 1.5 | Repeat laundry | DOOR | DOOR |
| 2.5 | Answer door | WASHED | WASHED |
| 3 | Retained door | WASHED | WASHED |
| 5.5 | Original laundry deadline passed | idle | WASHED |
| 6.8 | Refreshed deadline passed | idle | idle |
| 7.1 | Old door event without a retain flag | DOOR | DOOR |
| 7.4 | Rain behind door | DOOR | DOOR |
| 8.8 | Clear door after rain expires | idle | idle |

**Try to falsify the win:** make that second laundry input a genuine new cycle. Now the fixed rule drops it, while Still refreshes until 6.5 s. Neither can infer freshness from an unmarked boolean. Both accept the late door event. Filter at the source. This tests recovery after interruption, not crash recovery, quiet hours, or device-side acknowledgements.
