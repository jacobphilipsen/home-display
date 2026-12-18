# home-display

Turn a Google Nest Hub (2nd gen, 1024×600) into an always-on kitchen info display, starting with the weekly meal menu.

> **Status: first version in daily testing.** The app is in [`app/`](app/README.md) and runs with mock data (`MOCK_DATA=true`).
> Next: run unattended on a Raspberry Pi ([`docs/always-on-prompt.md`](docs/always-on-prompt.md)).
> How we got here: [existing solutions](docs/existing-solutions.md), [requirements](docs/requirements.md), [casting test](spike/results.md), [mockups](docs/mockups/README.md).

## Concept

- A small **Python web server** serves a display page designed for 1024×600 (large type, high contrast, no scrolling).
- A **caster** script sends the page to the Nest Hub over the LAN (Chromecast protocol, via `catt` / `pychromecast`) and re-casts it when the Hub falls back to its ambient clock.
- **Data:** lunches and dinners are all-day events in the Google Calendar "Planning", fetched server-side from its secret iCal URL (stored in `.env`, never committed).
- Header with date, time and weather (Open-Meteo, for the location set in `.env`). Dim night theme. Built for more panels later.
- Runs on a laptop first, then on a Raspberry Pi (Docker or systemd).

## Setup (later)

```bash
cp .env.example .env   # fill in your values, never commit .env
```

Commands to run the server, preview in the browser, cast once and run the keep-alive loop will be added once building starts.
