# Existing solutions to explore

Before building, check what already exists. For each one, note: works on Nest Hub? self-hosted? Google Calendar support? effort to set up? what's missing?

## Candidates

- **catt / DashCast**: cast any URL to a Chromecast/Nest Hub (`catt cast_site`). Likely the casting layer whatever else we choose.
- **Home Assistant + `cast` integration (HA Cast)**: casts HA dashboards to Nest Hubs; calendar cards exist. Heavy, but solves keep-alive and panels.
- **MagicMirror²**: mature modular dashboard (calendar, weather modules); made for kiosk screens, but could be cast.
- **DAKboard**: hosted family dashboard with calendar and weather; paid tiers.
- **Mealie / Tandoor / Grocy**: meal-planning apps with plans and shopping lists; could replace the calendar as data source.
- **Skylight / Hearth / similar**: commercial family calendar displays (for UX inspiration).
- **Immich / photo frame tools**: only if an idle photo mode is wanted.

## Findings

### catt + ha-catt-fix + ryanbarrett/catt-chromecast (from a Home Assistant blog write-up)

- **catt** (`catt -d <ip> cast_site <url>`) uses DashCast to show a web page on the Hub. This is our casting layer.
- **Problem:** the DashCast receiver closes when nothing is playing, so people re-cast every ~10 min. Per the ha-catt-fix README, DashCast replaces itself with the target site (`window.location = url`), so it can't keep itself alive.
- **ha-catt-fix** is a Home Assistant **Lovelace JS resource** (HACS custom repo, MIT, 31 stars, 12 commits). It embeds the Cast receiver code in the HA page and plays a dummy image every ~9 min, as HA's own Cast integration does. **It needs Home Assistant** and can't be used standalone as shipped.
- **ryanbarrett/catt-chromecast** is a ~44 MB Docker wrapper around catt, run with `-e ARGUMENTS='-d <ip> cast_site <url>'`. Docker Hub says it was last updated ~7 years ago. It adds nothing we can't get from `pip install catt`, so skip it.
- **Implication:** this solves keep-alive only if our page lives inside Home Assistant. Three routes:
  1. **Run HA** and make our page an HA dashboard/iframe card. This gets keep-alive for free, but HA is heavy for a Pi that does one job.
  2. **Re-implement the trick** in our own page (a hidden cast media player that plays a dummy image every ~9 min). This is still custom work, and we haven't verified it works outside HA.
  3. Fallback: re-cast loop via `catt` or `pychromecast` (current plan).
- **Issue tracker (7 issues, read):**
  - #5 (open, 2023): the script was dropped into **HADashboard (AppDaemon)**, a non-Lovelace page, and keep-alive worked. This is the best evidence that route 2 can work outside Lovelace.
  - #6 (closed, 2024): on two Nest Hub 2nd gen, the dummy media played at ~9 min but the cast still dropped after 8-18 min. It "fixed itself", cause unknown.
  - #7 (open, Nov 2025 to Mar 2026): the script may break regular Cast in current HA. One user removed it, then found casting "much more unreliable" (it refreshes, then falls back to the clock) and concluded there is "no perfect solution".
  - No issue mentions a firmware change.
- **Reliability warning:** HA community threads also describe DashCast casts to Nest Hubs becoming unreliable (one user: ~90% to ~10% of 10 hubs). Dates are unclear and I found nothing official from Google. DashCast is not officially supported.
- **Conclusion:** casting a custom page to a Nest Hub is possible but **best-effort**. Don't make it the only path.

### DAKboard

- Hosted. Free tier: 1 predefined screen, up to 2 calendars. Paid tiers reported at ~$6/mo (Essential) and ~$10/mo (Plus) by third parties; **unconfirmed on DAKboard's own pricing page**.
- iCal/ICS feeds reportedly work, so Google "Planning" via its secret iCal URL is possible. It wasn't confirmed in DAKboard's docs.
- Its screens are web pages, so `catt cast_site` could show one on the Hub. The keep-alive problem is the same.
- Limits: layouts are theirs, so no lunch/dinner split or "smart focus by time of day". The iCal URL goes to a third party.

### TRMNL

- E-ink, 1-bit, server-rendered images on a polling device. **Not a Nest Hub fit.** Hardware starts ~$139; BYOD license reported ~$50 (secondhand); self-hosted servers (LaraPaper, Inker) exist.
- **Useful as design inspiration:** a plugin/template model, with private plugins fed by webhook or API, and a few big glanceable numbers or lines per screen. That matches the "panels later" idea.

### MagicMirror²

- Node.js kiosk dashboard. The default calendar module reads iCal (Google secret address works) and combines calendars. Typically runs as Chromium kiosk on a Pi. Customisation means writing JS modules.
- **Risk:** April 2026 forum reports show Google calendars failing on v2.35 (`ical.expandRecurringEvent is not a function`, a `node-ical` parser problem). Pinning `node-ical@0.16.1` worked for one user and not another, who rolled back to v2.23.0.
- Verdict: capable, but meal-specific layout (lunch/dinner, smart focus) would still be a custom module, in Node rather than the planned Python.

### Mealie / Tandoor

- Self-hosted recipe managers with meal plans and shopping lists. Tandoor documents iCal export (per Cooklang, a competitor). Mealie has a documented REST API with meal plans but I found no iCal export (unverified).
- Verdict: only useful if meal planning moves out of Google Calendar. Not needed for v1.

### Skylight / Hearth

- Closed commercial displays. Skylight: ~$160-600 plus ~$79/yr Plus for photos and meal planning. Hearth: ~$629-699 plus ~$86/yr mandatory membership. Prices are from review sites; verify before buying.
- Not customisable, so UX inspiration only.

## Hardware options (the display is a separate choice from the page)

| Option | Cost | Reliability | Customisation | Notes |
|---|---|---|---|---|
| **Nest Hub (owned)**, cast via catt | $0 | Best-effort: drops, needs keep-alive, may break with Google changes | Full page, **display-only** (touch unlikely) | Good to try first because it is free |
| **Raspberry Pi + small screen**, Chromium kiosk | Pi + screen (not priced yet) | High: no cast, no timeout | Full, touch possible | The robust path; same web page works unchanged |
| **E-ink (TRMNL)** | ~$139+ device, or BYOD/DIY (license ~$50 reported, none for self-hosted BYOS) | High, low power | 1-bit, slow refresh, no clock seconds or colour | Great for a weekly menu, wrong for a live clock/weather header |

**Design implication:** build the page as a plain 1024×600 web page served by Python. Nest cast, Pi kiosk and (later) a rendered screenshot for e-ink are then just different "viewers" of the same page. This matches the TRMNL BYOS model, where a server renders an image and the device polls it.

## Comparison

| Solution | Nest Hub? | Calendar | Self-hosted | Effort | Verdict |
|---|---|---|---|---|---|
| catt (cast_site) | Yes, casting layer | n/a | Yes | Low | **Use** |
| ha-catt-fix | Yes, but only inside HA (reported working in AppDaemon HADashboard) | Via HA | Yes | Medium | **Study its keep-alive trick**; reliability mixed in 2026 issues |
| ryanbarrett/catt-chromecast | Yes | n/a | Yes | Low | Skip (stale wrapper) |
| DAKboard | Possible via cast_site | Google/iCal, 2 on free | No (hosted) | Low | Quick prototype; can't do custom meal logic |
| TRMNL | No (e-ink) | via plugins | BYOS possible | n/a | Inspiration only |
| Home Assistant | Yes | Yes | Yes | High | Only if we want it for other reasons |
| MagicMirror² | Possible via cast, natural on Pi | iCal (2026 parser bug on v2.35) | Yes | Medium | Alternative to building; still needs a custom module |
| Mealie / Tandoor | n/a | Tandoor iCal export; Mealie API | Yes | Medium | Later, only if meal planning leaves Google Calendar |
| Skylight / Hearth | No (own hardware) | Yes | No | Low | Inspiration only; subscription, not customisable |

## Sources

- [swiergot/ha-catt-fix](https://github.com/swiergot/ha-catt-fix)
- [ryanbarrett/catt-chromecast](https://hub.docker.com/r/ryanbarrett/catt-chromecast)
- [DAKboard subscription comparison](https://dakboard.freshdesk.com/support/solutions/articles/35000253343-dakboard-subscription-comparison)
- [TRMNL BYOD docs](https://docs.trmnl.com/go/diy/byod)
- [ha-catt-fix issues](https://github.com/swiergot/ha-catt-fix/issues?q=is%3Aissue)
- [MagicMirror calendar module docs](https://docs.magicmirror.builders/modules/calendar.html)
- [MagicMirror forum thread on 2026 calendar failure](https://forum.magicmirror.builders/topic/19845.rss)
- [Tandoor vs Mealie (selfhosting.sh)](https://selfhosting.sh/compare/mealie-vs-tandoor/)
- [Skylight vs Hearth Display](https://wetried.it/skylight-vs-hearth-display/)
- [HA community: casting to Nest Hubs became unreliable](https://community.home-assistant.io/t/casting-dashboards-to-google-nest-hubs-has-become-extremely-unreliable/580931)
