# Still · ambient playground

Download and open `index.html` directly in a modern browser. No install, server, network, account or device required. The same file works under `/still/` unchanged.

Pause, tap Laundry and Courier, then scrub to 20 seconds: the courier expires and laundry returns. Toggle Offline and advance to 55 seconds. Reconnecting won't resurrect stale laundry. Try Quiet with a meeting and a kitchen timer. Reset clears everything.

The clock is local; the one-pixel header marks the weekday from Monday to Sunday. The first signal starts a two-minute simulation. Events use whole seconds; changing the past forks the replay. Expand **Under the glass** for the latest five records. `decide(stream, t)` consumes ordered signals and switches; the Bar and Tile render the same decision independently. Only synthetic data, in memory.

## Regression test

With uv installed, run `uv run --with playwright playwright install chromium` once if needed, then `uv run --with playwright python check.py`. The suite runs offline in Chromium at desktop and two touch viewport sizes. Screenshots go to `.evidence/` (ignored).
