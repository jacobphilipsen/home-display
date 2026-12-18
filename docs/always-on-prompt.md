# Always-on: prompt for a Claude Code session on your own computer

**Why a separate session:** the keep-alive talks to the Nest Hub over the LAN, so the session must run on a machine on the same Wi-Fi as the Hub (a laptop first, then the Raspberry Pi), with the repo cloned.

**Scope:** make the display run unattended for days. Build the keep-alive into the app, package the app as services for a Raspberry Pi, and prove it with a multi-day soak test. No UI changes. Respect `CLAUDE.md`: secrets and device details live in `.env` (gitignored), never in git or chat.

---

## Prompt (copy from here)

I want my kitchen display to run unattended for days. The app in `app/` works: a stdlib Python server (`app/server.py`) serves a 1024×600 page that rotates screens and live-reloads, and I cast it to my Google Nest Hub with `catt`. Today the keep-alive is the throwaway `spike/watch.py`, run by hand on my laptop. Read `CLAUDE.md`, `app/README.md`, `spike/results.md` (all of it, especially the verdict) and `spike/watch.py` first.

**What we already know (from the spike and the first preview)**
- `catt cast_site` opens the DashCast receiver (app id `84912283`), which loads our URL. The idle Hub runs Backdrop (`E8C28D3C`).
- A **swipe down from the top ends the cast** at once; the Hub goes back to Backdrop. A keep-alive is mandatory.
- Every re-cast is a **full page load**. The page rebuilds itself from `/api/display`, so that is fine.
- **To change the URL you must `stop` first.** A `cast_site` while our page is showing does nothing.
- A plain cast survived 39+ minutes with no timeout on this Hub (CrKey 1.56). Longer runs are untested.
- On macOS the firewall blocks venv Pythons from serving on the LAN; `/usr/bin/python3` works. On the Pi this doesn't apply.
- The page polls `/api/version` every 2 s and reloads when `app/static` changes, and refetches data every 5 min.

**1. Keep-alive in the app** (`app/cast.py`)
- Reads `CAST_DEVICE_IP` (fallback: discover `CAST_DEVICE_NAME`), `HOST_LAN_IP` (auto-detect if empty) and `PORT` from the repo-root `.env`. Cast URL: `http://HOST_LAN_IP:PORT/`.
- On start: wait for the server to answer, then `stop` and cast.
- Watch the Hub with pychromecast status updates plus a poll every 5 s. If our DashCast session has been gone for `KEEPALIVE_GRACE` seconds (default 20), re-cast. Back off on repeated failures (20 s, 1 min, 5 min, cap at 5 min) and keep trying forever.
- Handle the Hub rebooting, dropping off Wi-Fi, or changing IP (rediscover by name), and the server not being up yet.
- **Also detect a frozen page:** add a tiny heartbeat from the page (e.g. `fetch('/api/beat')` every 30 s). If the cast looks alive but no heartbeat has arrived for 2 min, stop and re-cast.
- One log line per state change and per re-cast, with timestamps, written to stdout. Keep a daily summary line: re-casts, total downtime, longest session.
- Prefer pychromecast's DashCast controller over shelling out to `catt`, if it works the same; otherwise keep `catt`. Pin versions in `requirements.txt`. The server stays stdlib-only.
- Tests for the decision logic (when to re-cast, back-off) with a fake device, no network.

**2. Always-on on a Raspberry Pi** (`deploy/`)
- Two systemd services: `home-display-server` (runs `app/server.py`) and `home-display-cast` (runs `app/cast.py` from a venv), `Restart=always`, start at boot, running as a normal user. The caster starts after the server.
- `deploy/install.sh`: idempotent; creates the venv, installs requirements, and installs and enables the units. Ask me before running anything with `sudo`.
- Logs go to journald, size-capped. Document `journalctl` commands to watch them.
- If Docker is simpler, say why. It needs host networking for mDNS and casting.
- `docs/deploy.md`: how to set up a fresh Pi (OS, Wi-Fi, SSH, clone, `.env`, install, check), how to update (`git pull` + restart), and how to fix the Pi's and the Hub's IP addresses with a DHCP reservation on the router.
- Until the Pi arrives, everything must also run on my Mac: give one command that starts server and caster together, and keep the Mac awake with `caffeinate`.

**3. Soak test** (`docs/soak-test.md`)
- Run it for at least one night, then a full week. Log every drop, its cause if known (swipe, Hub reboot, Wi-Fi, firmware), and the time to recover.
- Test on purpose and record: swipe down; Hub power-cycle; router reboot; server restart; Pi reboot. Each must recover with no action from me.
- Check the Hub at night: brightness with the dim theme in a dark kitchen, and whether auto-brightness copes. Tell me exactly what to look at.
- Check the clock on the Hub against real local time (the `TIMEZONE` in `.env`). Trust tzdata over older notes about the UTC offset.
- End with a short verdict: can it run unattended, what still breaks it, and whether the Pi + screen (Chromium kiosk) fallback is needed.

**Rules**
- Secrets and device details only in `.env`; update `.env.example` with placeholders for any new setting.
- Don't change the page's look. Only add the heartbeat call.
- Ask before installing anything outside a venv or using `sudo`. If a step needs me to look at the Hub or touch the router, tell me exactly what to do and wait.
- Work on a branch, commit as you go, and open a draft PR.
