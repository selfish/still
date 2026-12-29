# Still · ambient playground

Download and open `index.html` directly in a modern browser. No install, server, network, account or device required. The same file works under `/still/` unchanged.

Pause, tap Laundry and Courier, then scrub to 20 seconds: the courier expires and laundry returns. Toggle Offline and advance to 55 seconds. Reconnecting won't resurrect stale laundry. Try Quiet with a meeting and a kitchen timer. Reset clears the replay, not your design.

The clock is local; the one-pixel header marks the weekday from Monday to Sunday. The first signal starts a two-minute simulation. Events use whole seconds; changing the past forks the replay. Expand **Under the glass** for the latest five records. `decide(stream, t)` consumes ordered signals and switches; the Bar and Tile render the same decision independently. Only synthetic events, in memory.

## Signal Studio

Pause, tap Laundry, then open **Signal Studio**. Try `TEA UP` on Bar and `TEA` on Tile. Choose a stamp or draw a 7 × 7 icon, choose a light, and leave priority 3 and lifetime 30 seconds. **Save locally** replaces one design slot in this browser; **Send now** tests the draft without writing storage. Tap Kitchen timer, then seek to 12 seconds (tea returns), 30 (laundry returns), 55 (clock). Dismiss affects one occurrence. Changes to your design don't redraw old events. Studio is local even in simulated Offline mode. Only priority 5 gets through Quiet.

Use **Import or export** for a portable copy. Browser storage for `file:` URLs may be unavailable or tied to the file path. Import previews only; it never sends or saves. A v1 file is one UTF-8 JSON object, at most 2048 bytes, exactly these seven unique fields:

```json
{"version":1,"bar":"TEA UP","tile":"TEA","color":"Mint","priority":3,"ttl":30,"icon":"0101000001010000000001111110100010110001100111000"}
```

Bar (1–7) and Tile (1–4) use uppercase A–Z, digits, colon and internal spaces. Colors: Apricot, Mint, Sky, Lilac, Rose. Priority 1–5 and lifetime `ttl` 1–120 seconds are integers. Icon: 49 binary digits, left to right, top to bottom, at least one `1`.

## Regression test

Run `uv run --offline --with playwright python test_attention.py` and `uv run --offline --with playwright python test_studio.py` alongside the playground checks with dependencies cached.

With uv installed, run `uv run --with playwright playwright install chromium` once if needed, then `uv run --with playwright python check.py`. The suite runs offline in Chromium at desktop and two touch viewport sizes. Screenshots go to `.evidence/` (ignored).
