# Still · ambient playground

[Open Signal Studio](https://still.nit.ai/?studio) · [Try the playground](https://still.nit.ai/)

Design a signal and send it to both displays in your browser. No install, account or device required. The hosted playground never connects to the optional companion. For offline use, open `index.html` directly.

Pause, tap Laundry and Courier, then scrub to 20 seconds: the courier expires and laundry returns. Toggle Offline and advance to 55 seconds. Reconnecting won't resurrect stale laundry. Try Quiet with a meeting and a kitchen timer. Reset clears the replay, not your design.

The clock is local; the one-pixel header marks the weekday from Monday to Sunday. The first signal starts a two-minute simulation. Events use whole seconds; changing the past forks the replay. Expand **Under the glass** for the latest five records. `decide(stream, t)` consumes ordered signals and switches; the Bar and Tile render the same decision independently. Only synthetic events, in memory.

## Signal Studio

Pause, tap Laundry, then open **Signal Studio**. Try `TEA UP` on Bar and `TEA` on Tile. Choose a stamp or draw a 7 × 7 icon, choose a light, and leave priority 3 and lifetime 30 seconds. **Save locally** replaces one design slot in this browser; **Send now** tests the draft without writing storage. Tap Kitchen timer, then seek to 12 seconds (tea returns), 30 (laundry returns), 55 (clock). Dismiss affects one occurrence. Changes to your design don't redraw old events. Studio is local even in simulated Offline mode. Only priority 5 gets through Quiet.

Use **Import or export** for a portable copy. Browser storage for `file:` URLs may be unavailable or tied to the file path. Import previews only; it never sends or saves. A v1 file is one UTF-8 JSON object, at most 2048 bytes, exactly these seven unique fields:

```json
{"version":1,"bar":"TEA UP","tile":"TEA","color":"Mint","priority":3,"ttl":30,"icon":"0101000001010000000001111110100010110001100111000"}
```

Bar (1–7) and Tile (1–4) use uppercase A–Z, digits, colon and internal spaces. Colors: Apricot, Mint, Sky, Lilac, Rose. Priority 1–5 and lifetime `ttl` 1–120 seconds are integers. Icon: 49 binary digits, left to right, top to bottom, at least one `1`.

## Optional local input · Python 3.9+, no dependencies

Keep `companion.py` beside `index.html`. In that folder run `python3 companion.py serve` and open **http://127.0.0.1:8787/** on the same machine. Use **Open playground → Signal Studio → Import or export → Export design**. Put the downloaded `still.json` beside the script, or substitute its path below. The example JSON above also works. In a second terminal:

```sh
python3 companion.py send still.json
# Tap Kitchen timer in the local input tab. Tea returns after 12 s.
python3 companion.py send still.json  # refresh or replace the same source
python3 companion.py clear            # also withdraws a waiting signal
```

Stop with Ctrl+C. For another port use `--port 8788` before each subcommand. `/studio` is the standalone playground; `/` uses the same decisions and canvases on a continuous wall clock, without scrubbing. Dismiss is per page, not a command to the sender. Reload reads the current source with only its remaining lifetime. Quiet and example keys are per tab.

Only use synthetic signals on a trusted machine. No authentication: other local processes can read or replace this one in-memory slot. Do not proxy or expose the port. The CLI posts the design to `/send` or literal `{}` to `/clear`, with `Content-Type: application/json` and `X-Still: 1`. Browser writes are rejected. The live tab polls same-origin `GET /signal` with `X-Still: 1` every half second for `{revision, expires, design}` (opaque revision, Unix milliseconds, design or null). This is latest state, not guaranteed delivery: rapid changes can coalesce. No external requests or background service. The standalone file never polls.

**Next adapter (not connected):** On the same host, map one allowlisted Home Assistant state or MQTT topic to a fixed exported design. On a fresh rising edge send that file; on reset clear it. Ignore retained, expired or out-of-order messages; never turn payloads into commands or filenames. Keep broker access outside Still.

## Regression test

`uv run --offline --with playwright python -B test_companion.py` starts and closes an ephemeral loopback listener, checks rejected requests and takes an actual browser export through CLI input to both displays.

Run `uv run --offline --with playwright python test_attention.py` and `uv run --offline --with playwright python test_studio.py` alongside the playground checks with dependencies cached.

With uv installed, run `uv run --with playwright playwright install chromium` once if needed, then `uv run --with playwright python check.py`. The suite runs offline in Chromium at desktop and two touch viewport sizes. Screenshots go to `.evidence/` (ignored).
