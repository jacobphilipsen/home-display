# Casting spike: prompt for a Claude Code session on your own computer

**Why a separate session:** casting needs the Nest Hub on the same LAN as the machine running the test. The cloud session can't reach it. Run this on a laptop connected to the same Wi-Fi as the Hub, with the repo cloned.

**Scope:** a throwaway experiment to decide whether casting a custom page is dependable enough. No calendar parsing and no real app code. Everything goes in `spike/`, which can be deleted. Respect CLAUDE.md: secrets in `.env` (gitignored), never commit the Hub's IP or name.

---

## Prompt (copy from here)

I want to find out whether casting a custom web page to my Google Nest Hub (2nd gen, 1024×600) is reliable enough for an always-on kitchen display. This is a **throwaway spike** in `spike/`, not the real app. Read `CLAUDE.md`, `docs/existing-solutions.md` (section on ha-catt-fix) and `docs/requirements.md` first.

**Setup**
1. Create `spike/` with its own venv. Install `catt` and `pychromecast`. Put the Hub's name or IP in `spike/.env` (gitignored; add `spike/.env` to `.gitignore` if needed, and make a `spike/.env.example`).
2. Find the Hub with `catt scan` and confirm `catt -d <hub> info` works. If discovery fails, tell me what to check (same subnet, mDNS/client isolation on the router).

**Test page** (`spike/page/index.html`, plain HTML/CSS/JS, designed for 1024×600)
- Huge clock (seconds shown) and the date.
- A counter that increments every second, and the page-load time, so I can see at a glance whether the page reloaded or froze.
- A heartbeat: every 10 s the page `fetch`es `/beat?ts=...` on the server, so the server log proves the JS is still running on the Hub.
- A dim "night" theme toggled by `?theme=night` in the URL.
- Large text with high contrast; nothing small. Include one line of 14px and one of 24px text so I can judge legibility from across the kitchen.
- Serve it with a tiny Python server (`spike/server.py`) bound to `0.0.0.0` that logs every request with a timestamp. The Hub fetches the page itself, so the URL must use the laptop's **LAN IP**, not `localhost`.

**Experiments** (run in order, log results to `spike/results.md` with timestamps; I will do the physical observations, you write the scripts and tell me exactly what to look at)
1. **Baseline:** `catt -d <hub> cast_site http://<lan-ip>:<port>/`. Does the page load? Does it render correctly at 1024×600 (no scrollbars, nothing cropped)? Does the Hub's own UI overlay anything?
2. **Timeout:** leave it alone. Use the heartbeat log plus a `pychromecast` status poller (`spike/watch.py`) that logs the Hub's current app and state every 5 s, so we know when and how it falls back to the ambient clock. Run it for at least 30 minutes, ideally an hour.
3. **Naive keep-alive:** a loop that re-casts only when the poller says our app is no longer running (not blindly every N minutes). Measure: how long does the cast survive, how long is the gap on recast, and is there a visible flash or sound?
4. **ha-catt-fix trick:** read `ha-catt-fix.js` from https://github.com/swiergot/ha-catt-fix and explain what it does. Then try to port the keep-alive idea into the test page (the page makes the cast receiver play a dummy media item about every 9 min). Issue #5 on that repo reports it working in a non-Home-Assistant page (AppDaemon HADashboard). Tell me honestly if it can't work outside HA, and why. Compare survival time against experiment 3.
5. **Interaction:** does touching the Hub do anything? Does the screen stay on? What happens on a voice command ("Hey Google, what's the weather")? Does the page come back afterwards?
6. **Night:** cast `?theme=night`. Check brightness. Can the Hub's auto-brightness be left alone?
7. **Resilience:** what happens if the laptop sleeps, the Wi-Fi drops, or the server restarts? Does recast recover on its own?

**Output**
- `spike/results.md`: a table of each experiment with outcome, durations and anything surprising.
- A short verdict at the end: **go / no-go / go with a Pi fallback** for casting as the v1 display, with the single biggest risk.
- Do not commit anything in `spike/` except scripts and `results.md`. Do not commit `.env`.

Ask before installing anything outside the venv. If a step needs me to look at the Hub, tell me exactly what to check and wait for my answer rather than guessing.
