# Still · Rehearse your notifications

**[Verdict: narrow](CHALLENGE.md#decision).** Keep the simulator. For a fixed order, use an ordinary automation. No full product build.

[![Still — The laundry can wait.](story/share.png)](https://still.nit.ai/)

A doorbell should interrupt the laundry. A weather update shouldn’t interrupt the doorbell. And when the door is answered, is the laundry reminder still useful?

**[Try the 3-alert experiment](https://still.nit.ai/)** with no sign-up or hardware. Switch the rule, acknowledge the doorbell or change the timing. Still uses the same inputs for every rule. It’s a prototype for people who already use a small display and are tired of debugging automations one notification at a time.

- **Try your own interruption:** [Open Studio](https://still.nit.ai/playground.html?studio), change the cup, then choose **Rehearse this signal**. With the default TEA UP, the door wins at 9s. Press **Next change**: the door clears at 10s and your stamp returns. Set the first lifetime to 10s and it won't return. No save needed.
- Stamped scenes fit six Bar characters and 60 seconds. Links include the stamp, color, labels and rules in a v2 fragment. Use invented data. Older text scenes still use v1. Clock replay includes the art; the Node-RED export uses text and color only. Tile remains in Studio.
- **Try it on hardware:** [five real framebuffer samples](story/desk.json) from one AWTRIX 3 v0.98 replay. The test checks the samples against the exported pixels, not optics, continuous timing, user adoption or NG compatibility.
- **Help decide whether to build this:** [share a collision or a simpler solution](https://github.com/selfish/still/issues/new?template=collision.yml). Please keep examples anonymous. No trackers, sign-up list, or unpublished cloud service.

**[Can one Node-RED function beat Still?](CHALLENGE.md)** It matched the interruption and recovery, and kept a deadline that Still extended on duplicate input. See the runnable trace, alternatives and public reports.

## Tools

[Rehearse competing alerts](https://still.nit.ai/rehearsal/) · [Open Signal Studio](https://still.nit.ai/?studio) · [Try the playground](https://still.nit.ai/playground.html)

Design a signal and send it to both displays in your browser. No install, account or device required. The hosted playground never connects to the optional companion. For offline use, open `playground.html` directly.

Pause, tap Laundry and Courier, then scrub to 20 seconds: the courier expires and laundry returns. Toggle Offline and advance to 55 seconds. Reconnecting won't resurrect stale laundry. Try Quiet with a meeting and a kitchen timer. Reset clears the replay, not your design.

The clock is local; the one-pixel header marks the weekday from Monday to Sunday. The first signal starts a two-minute simulation. Events use whole seconds; changing the past forks the replay. Expand **Under the glass** for the latest five records. `decide(stream, t)` consumes ordered signals and switches; the Bar and Tile render the same decision independently. Only synthetic events, in memory.

## Rehearsal

Open [Rehearsal](https://still.nit.ai/rehearsal/) to compare three ways to handle the same arrivals. At 9s, the default kitchen shows WASHED in a queue, RAIN with replacement, and DOOR with priority. Change the deadlines, step through the differences, or copy a URL to reproduce a scene. The fragment contains labels and timings; avoid private text.

**Queue** and **Replace** model the documented [AWTRIX NG notification stack](https://blueforcer.github.io/awtrix-ng/esp32/reference/payload/#hold-and-stack) in isolation. The same duration is used as a freshness deadline in Still. A priority winner can resume only until its original deadline, never for a fresh lifetime. Ties favor later arrivals, then later rows. This is a policy comparison, not firmware emulation. AWTRIX NG can implement richer policies with scripting too.

[Quiet desk](https://still.nit.ai/rehearsal/#desk) lets only priority 5 through from 3s until 14s. Step from 9s: CALL is acknowledged at 10s, MEET expires unseen at 12s and BUILD returns at 14s with 10s left. Wait is total time alive but not displayed. Clear times are absolute scene seconds. The striped band and clear events apply only to Still: the other lanes are plain sends, not an attempt to simulate named dismissal, scripts or queue overflow. NG supports dismissing even a queued notification by name.

In Node-RED, start and clear buttons and a boolean `quiet` input replace the scene timings; true enters quiet and false exits. Quiet starts off, so an external schedule would need to reassert its state after redeploy. This is not a wall-clock scheduler.

**Export test flow** produces a Node-RED flow with manual Inject buttons, one Function, and Debug only. Import into a test workspace. Each start button triggers one source; `signal/1` etc. take boolean `true` to refresh or `false` to withdraw it. The flow uses arrival time, not the example timeline, and forgets state on redeploy. It ignores retained inputs; filter stale or untrusted upstream events before this flow. There are no MQTT nodes or credentials. Inspect `msg.topic` and `msg.payload` against the [NG MQTT reference](https://blueforcer.github.io/awtrix-ng/esp32/reference/mqtt/) before considering a real clock. Messages use named notifications, `stack:false` and remaining `durationMs`, not AWTRIX 3 syntax. Assume one writer, no other queued notifications, a stable clock and no device-side dismissal. No hardware is required or controlled by the website.

## Signal Studio

Pause, tap Laundry, then open **Signal Studio**. Try `TEA UP` on Bar and `TEA` on Tile. Choose a stamp or draw a 7 × 7 icon, choose a light, and leave priority 3 and lifetime 30 seconds. **Save locally** replaces one design slot in this browser; **Send now** tests the draft without writing storage. Tap Kitchen timer, then seek to 12 seconds (tea returns), 30 (laundry returns), 55 (clock). Dismiss affects one occurrence. Changes to your design don't redraw old events. Studio is local even in simulated Offline mode. Only priority 5 gets through Quiet.

Use **Import or export** for a portable copy. Browser storage for `file:` URLs may be unavailable or tied to the file path. Import previews only; it never sends or saves. A v1 file is one UTF-8 JSON object, at most 2048 bytes, exactly these seven unique fields:

```json
{"version":1,"bar":"TEA UP","tile":"TEA","color":"Mint","priority":3,"ttl":30,"icon":"0101000001010000000001111110100010110001100111000"}
```

Bar (1–7) and Tile (1–4) use uppercase A–Z, digits, colon and internal spaces. Colors: Apricot, Mint, Sky, Lilac, Rose. Priority 1–5 and lifetime `ttl` 1–120 seconds are integers. Icon: 49 binary digits, left to right, top to bottom, at least one `1`.

## Optional local input · Python 3.9+, no dependencies

Keep `companion.py` beside `playground.html`. In that folder run `python3 companion.py serve` and open **http://127.0.0.1:8787/** on the same machine. Use **Open playground → Signal Studio → Import or export → Export design**. Put the downloaded `still.json` beside the script, or substitute its path below. The example JSON above also works. In a second terminal:

```sh
python3 companion.py send still.json
# Tap Kitchen timer in the local input tab. Tea returns after 12 s.
python3 companion.py send still.json  # refresh or replace the same source
python3 companion.py clear            # also withdraws a waiting signal
```

Stop with Ctrl+C. For another port use `--port 8788` before each subcommand. `/studio` is the standalone playground; `/` uses the same decisions and canvases on a continuous wall clock, without scrubbing. Dismiss is per page, not a command to the sender. Reload reads the current source with only its remaining lifetime. Quiet and example keys are per tab.

Only use synthetic signals on a trusted machine. No authentication: other local processes can read or replace this one in-memory slot. Do not proxy or expose the port. The CLI posts the design to `/send` or literal `{}` to `/clear`, with `Content-Type: application/json` and `X-Still: 1`. Browser writes are rejected. The live tab polls same-origin `GET /signal` with `X-Still: 1` every half second for `{revision, expires, design}` (opaque revision, Unix milliseconds, design or null). This is latest state, not guaranteed delivery: rapid changes can coalesce. No external requests or background service. The standalone file never polls.

**Next adapter (not connected):** On the same host, map one allowlisted Home Assistant state or MQTT topic to a fixed exported design. On a fresh rising edge send that file; on reset clear it. Ignore retained, expired or out-of-order messages; never turn payloads into commands or filenames. Keep broker access outside Still.

## Clock replay

[Open Quiet desk](https://still.nit.ai/rehearsal/#desk) → **Play on a real clock**. Download the replay and [Python player](rehearsal/clock.py) into one folder. Use Python 3.9+; no dependencies. Inspect the actual bitmaps offline, then optionally play once:

```sh
python3 clock.py still-clock.json
python3 clock.py still-clock.json --ip ADDRESS
```

Replace ADDRESS with the private IPv4 address of an idle 32 × 8 AWTRIX 3 v0.98 clock. Use only on a trusted, low-latency LAN: the local HTTP API is unencrypted, without authentication. Verify the ID against your intended device before typing it. Use a spare unit with no other notification writers; `stack:false` can replace another notification. An off or nonstandard app at preflight stops playback. No broker, firmware change, stored settings, sound or wake command. Ctrl-C stops future sends; the last notification times out by itself.

This plays the resolved Still lane from zero, not a live event feed or the NG flow. Each visible interval becomes one timed bitmap, gaps send nothing. AWTRIX 3 uses whole seconds: network and transition latency can shift boundaries. The player compares a sample of each interval against `/api/screen` and checks for normal rotation after the final timeout. A mismatch stops future sends. It checks the framebuffer, not the physical LEDs or continuous timing. The replay contains labels, times and pixels, never a device address.

## Regression test

`uv run --with playwright python -m unittest test_rehearsal` runs the comparison and exports a short test scene. Set `STILL_TEST_LIVE=1` to run against the public site. To exercise the exported Inject and Function nodes with a test sink instead of Debug, run from the repository root (Node 22):

```sh
repo="$PWD"
tests=$(mktemp -d)
(cd "$tests" && npm install --ignore-scripts --no-fund --no-audit node-red@5.0.12 node-red-node-test-helper@0.3.5 && NODE_PATH="$PWD/node_modules" node --test "$repo/test_flow.cjs")
```

The temporary npm directory is disposable. No Node dependency is needed to serve the website.

`uv run --offline --with playwright python -B test_companion.py` starts and closes an ephemeral loopback listener, checks rejected requests and takes an actual browser export through CLI input to both displays.

Run `uv run --offline --with playwright python test_attention.py` and `uv run --offline --with playwright python test_studio.py` alongside the playground checks with dependencies cached.

With uv installed, run `uv run --with playwright playwright install chromium` once if needed, then `uv run --with playwright python check.py`. The suite runs offline in Chromium at desktop and two touch viewport sizes. Screenshots go to `.evidence/` (ignored).
The landing page uses a self-hosted Latin subset of Bricolage Grotesque from Fontsource under the [SIL Open Font License](story/OFL.txt).
