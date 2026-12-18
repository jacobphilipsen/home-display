# Casting spike: results

Throwaway spike: can a custom page cast to the Nest Hub (2nd gen, 1024×600) work as an always-on kitchen display?
Device details are in `spike/.env` (gitignored); this file says "the Hub" and "the laptop".

**All times in this file and in the logs are laptop time, which is UTC.** The Hub's clock (and so the page's clock, rendered on the Hub) shows UTC+1. Both clocks agree on the actual instant: the heartbeat `ts` matches the server's log time to within a second. Only the timezone setting differs.

## Setup (2026-12-12)

| Time | Step | Outcome |
|---|---|---|
| 12:04 | venv `spike/.venv`: catt 0.13.3, PyChromecast 14.1.1, zeroconf 0.154.1 | ok |
| 12:05 | `catt scan` | Hub found at once ("Google Nest Hub"), plus a Nest Mini. mDNS works across the LAN. |
| 12:05 | `catt -d <hub> info` | ok. Idle Hub runs **Backdrop** (`E8C28D3C`, ambient clock/photos) with `is_stand_by: True`. |
| 12:07 | Server reachable from LAN? | **No, at first.** macOS firewall is on (stealth mode) and blocks the pyenv Python. Workaround without changing the firewall: run `server.py` (stdlib only) with `/usr/bin/python3`, which is already allowed. **On a Pi this doesn't apply**, but it's a trap for anyone running the real server on a Mac. |
| 12:08 | Port | 8765 was already used by another local preview server, so the spike uses **8780**. |
| 12:08 | `watch.py` against the Hub | ok, status push and 5 s poll both work. |

How to run:

```sh
cd spike
/usr/bin/python3 server.py                     # terminal 1: page + request log (server.log)
.venv/bin/python watch.py                      # terminal 2: status log (watch.log); add --keepalive for exp 3
.venv/bin/catt -d $HUB cast_site "http://$LAN_IP:8780/"      # add ?ka=1 / ?theme=night
```

Page URL options: `?theme=night`, `?ka=1` (ha-catt-fix keep-alive), `&ka_min=N` (dummy interval, default 9).

## Experiments

| # | Experiment | Started | Outcome | Durations | Surprises |
|---|---|---|---|---|---|
| 1 | Baseline cast | 12:09:44 | Logs: Backdrop → none → DashCast "Application ready" in ~2 s; the Hub fetched the page 3 s after the catt command. Page reports viewport **1024×600, doc 1024×600, dpr 1, fits**. Heartbeat every 10.0 s. **Visual (owner):** clock/date/tick shown; red frame and all 4 corner squares visible (nothing cropped); no scrollbar, no Hub UI on top; 24px *and* 14px lines legible from the usual kitchen spot. Flash/sound at cast start: not observed. | cast → page JS running: ~3 s | Hub UA: Fuchsia, Chrome 152, CrKey 1.56. `standby=True` stays set even while our page shows. |
| 2 | Timeout (no keep-alive) | 12:09:46 → 12:49 | **No timeout.** DashCast stayed "Application ready" for the whole run. One page load (`7mjzjz`) the whole time, no reload. 236 heartbeats, 9.7–10.2 s apart; the only gaps came from the laptop sleeping (12:13–12:15). No fallback to Backdrop. | survived ≥ 39 min, stopped by us | The widely reported ~10 min DashCast drop did **not** happen on this Hub/firmware (CrKey 1.56). It may still happen later or at random; the keep-alive watcher (exp 3) keeps logging. |
| 3 | Naive keep-alive (re-cast on drop) | 12:49:30 (`watch.py --keepalive --grace 30`) | Drop #1 (caused by the swipe down, exp 5): page hidden 12:51:23, Backdrop 12:51:25, heartbeat SILENT 12:51:47, re-cast 12:51:55, DashCast ready 12:51:58, new page load `vjfq74` with first heartbeat 12:51:59. Recovered with no manual action. | screen without our page ~36 s, of which 30 s is the grace period; re-cast itself → page running ~3-4 s (catt 2.1 s) | Every re-cast is a full page reload (new load id), so the real app must restore its state from the server, not keep it in the page. Flash/sound on re-cast: not observed (owner didn't watch it; considers the swipe a deliberate "dismiss", so a short gap is acceptable). |
| 4 | ha-catt-fix trick in our page (`?ka=1`) | 12:54:33 | **The port works outside HA.** Page load `dtfnbc`: CAF SDK loaded, `getDeviceCapabilities()` non-null (touch, display), receiver READY in ~1 s, dummy #1 played 12:54:42, Hub fetched `/dummy.png` from our server. Hub status text changed from "Application ready" to `Casting: Dummy 13:54:42 GMT+0100 (Central European Standard Time)`: the Hub now sees an active media session. CAF's `touch-controls` and style div were injected and removed, as in ha-catt-fix. **Visual (owner):** keep-alive line shows the dummy; **nothing new on screen** (no media bar, no title, no image box). Phone notifications: not checked. **Swipe down still ends the cast** at once, even with the media session (12:56:11 hidden → 12:56:12 Backdrop); the watcher re-cast it 12:56:46, the new page `y97nca` had its receiver ready and dummy #1 played at 12:56:50 (screen without our page ~39 s). Survival: **not measured long enough to compare**. The night test interrupted it after ~3 min, and the Hub never dropped a plain cast by itself anyway (exp 2), so there was no failure for the trick to prevent. | ~1-3 min per run, stopped by us | The trick costs nothing visible on screen and is ~60 lines, but its benefit on this Hub is unproven. Shutting down a `?ka=1` page logs a harmless `Script error.` from the CAF SDK. | **Changing the URL needs `catt stop` first.** A plain `cast_site` while our page is showing printed "Casting…" but did nothing: once DashCast hands over to our page, nothing on the Hub is listening for a new URL. The real caster must stop and re-cast to change pages, e.g. for the day/night switch. |
| 5 | Interaction (touch, voice) | 12:51 | **Tap** and **swipe up** from the bottom: page stays, the cast continues. **Swipe down from the top ends the cast**: the Hub goes back to Backdrop within ~2 s (the page first reports `visibility=hidden`, then the DashCast session ends). No menu or confirmation; the page disappears straight away. The keep-alive brought it back (exp 3). Voice: **skipped**, the household doesn't use voice. | | One swipe down, e.g. a child playing with it or someone wiping the screen, kills the display, so a keep-alive watcher is **mandatory**, not optional. |
| 6 | Night theme / brightness | 12:57:29 (`?theme=night&ka=1`) | Page loads and the night theme applies (`theme=night` in the heartbeat; receiver and dummy fine). **Brightness and auto-brightness: postponed** by the owner, to be checked in the dark later. | | Night needs `catt stop` + re-cast to switch from the day page (see exp 4). |
| 7 | Resilience (laptop sleep, Wi-Fi, server restart) | 12:13:52 (unplanned) | **Short laptop sleep (~76 s, idle sleep):** cast survived, page JS kept running (tick kept counting), 7 heartbeats failed and then resumed by themselves, no page reload. Watcher reconnected on its own. Wi-Fi drop / server restart: **not tested** (postponed). | laptop asleep ~76 s, heartbeat gap 81.8 s | The laptop idle-sleeps after ~20 min, so a Mac can't host this without `caffeinate`. From 12:18 the spike runs under `caffeinate -i -s`. |

## Experiment notes

### 4. What ha-catt-fix.js does (read 2026-12-12)

The whole script is about 100 lines and has nothing Home-Assistant-specific except the dummy image URL:

1. Runs only on Cast devices (`CrKey` in the user agent).
2. Loads Google's **CAF receiver SDK** (`cast_receiver_framework.js`) into the page.
3. Gets `CastReceiverContext`, adds a hidden `<cast-media-player>`, starts the context with
   `disableIdleTimeout = true` and a status text.
4. On `READY`, plays a **dummy media item** (an image, `StreamType.NONE`) through the player manager, and repeats every **9 minutes**.
5. Uses MutationObservers to remove the `<touch-controls>` element and a `--cast-controls` style div that CAF injects, which otherwise block touch and scrolling on the Hub.

**Why it can work outside HA:** `catt cast_site` calls DashCast with `force=True` (checked in catt's source), so DashCast does `window.location = url`. Our page then *becomes* the receiver document of the DashCast session, and it can load the CAF SDK and act as a media receiver, as HA's own cast receiver does. Issue #5 (AppDaemon HADashboard) is the same setup, so there's no reason it's tied to HA.

**Why it might not work:** it depends on undocumented behaviour. The page starts a second receiver context inside a session that belongs to a third-party app (DashCast). Google can change idle handling in firmware at any time. Issue #6 reports drops after 8-18 min on two 2nd-gen Hubs, even with the dummy media playing.

Port: `page/index.html` with `?ka=1`. The dummy image comes from our own server (`/dummy.png`), so each dummy play also shows up in `server.log`. CAF lifecycle events go to the server log as `EVENT ... msg=ka-*`.

## Not yet tested

- Night brightness and the Hub's auto-brightness in a dark kitchen (exp 6).
- Server restart and Wi-Fi drop (rest of exp 7). Expectation from what we did see: the page keeps running and its heartbeat recovers once the server is back, but **the page can't fetch new data while the server is down**. A Wi-Fi drop on the Hub side may end the cast; the watcher would then re-cast once the network is back.
- Long runs: hours and overnight. The longest single cast was 39 min. The known DashCast drops (~10 min, or random) may still show up over a day; the keep-alive watcher logs them.
- Voice: skipped on purpose (not used in this household).

## Verdict

**Go, with a Pi fallback.** Casting works well enough for the v1 display, as long as a keep-alive watcher runs next to it.

- The page renders exactly at 1024×600, with nothing cropped and no Hub UI on top; even 14px text is legible from across the kitchen.
- On this Hub (CrKey 1.56) a plain cast did **not** time out in 39 min, so the "re-cast every 10 min" problem from the forums didn't show up.
- Recovery is fast and automatic: the watcher re-casts in ~2 s and the page runs ~1 s later. Almost all of the ~36 s of downtime was our own 30 s grace period, and it can be shortened.
- The ha-catt-fix trick works outside HA (confirmed, not just from issue #5) and is invisible on screen. Keep it as an optional flag, since its benefit here is unproven.
- What v1 needs because of this: a server-side watcher that re-casts on drop (`stop` before changing URL); a page that rebuilds itself from the server on every load (each re-cast is a fresh page); and an always-on host. The laptop idle-sleeps after ~20 min and its firewall blocks the venv Python, so the host should be a Pi from the start.
- Keep the page a plain 1024×600 web page, so a Pi + screen in Chromium kiosk mode can replace the Hub without rework if casting breaks.

**Biggest risk:** the whole display depends on **DashCast, an unofficial third-party receiver app, plus undocumented Cast behaviour**. A Google firmware update, or DashCast being taken down, could end it overnight, and there's nothing we could fix on our side. That is why the Pi + screen fallback should stay a real option, and why the page must not use anything Cast-specific beyond the optional keep-alive.
