# Kitchen display app (first preview)

Layout B from `docs/mockups/`, fed by real calendar data. Stdlib-only Python 3.9+, no install needed.

```sh
cp .env.example .env          # set ICAL_URL (or MOCK_DATA=true), HOST_LAN_IP, CAST_DEVICE_IP, PORT
/usr/bin/python3 app/server.py                 # on macOS use /usr/bin/python3 (firewall, see spike/results.md)
open http://localhost:8780/                    # browser preview; ?time=22:30 fakes the clock, ?theme=night
/usr/bin/python3 -m unittest discover -s app/tests
```

Cast once (catt from the spike venv; `stop` first, a running page ignores a new URL):

```sh
catt -d $CAST_DEVICE_IP stop && catt -d $CAST_DEVICE_IP cast_site "http://$HOST_LAN_IP:$PORT/"
```

- `ICAL_URL`: "Planning" calendar (meals `L: …` / `D: …` as all-day events, plus any timed events). `https://` or `file://`, so a local `.ics` snapshot works for testing.
- `EVENTS_ICAL_URL`: optional "big events" calendar; its events fill the days and the "Coming up" panel.
- `CAL_<NAME>`: a person's calendar (e.g. `CAL_ALEX`, `CAL_SAM`). Its event titles show in that person's colour (purple, rose, …, by order); an event in two calendars shows once in the normal text colour. The Planning screen has a small legend. Invitations the owner declined are hidden (owner read from the Google secret URL). Only the owner can see a calendar's secret address.
- Calendars are cached for `REFRESH_MIN` (default 5); on a failed fetch the last good data stays and the header shows "calendar not updating".
- The page refetches every 5 min and at midnight, switches to the dim theme 22:00–07:00 and swaps tomorrow into the large panel from 22:00.

Screens (`SCREENS`, rotated every `ROTATE_SEC` seconds; prototype since 2026-12-13):

- `classic`: the single Layout B overview (meals, events, look-ahead).
- `food`: today's menu: lunch and dinner side by side, each with a short note from the event description (first paragraph shown in full, shrunk to fit down to 24px; a "Tip:" line; the "Serves 4 · 30 mins" line and URLs are left out). Skipped in the rotation from 22:00.
- `food-tomorrow`: the same for tomorrow.
- `planning`: today and tomorrow's events per person, plus up to 8 "Coming up" items.
- `fun`: countdowns to highlights (titles starting with an emoji, birthdays/parties, all-day events of 3+ days), a 5-day forecast and the moon phase.

The header keeps the clock, date and weather on every screen. While editing, pin one screen with `?screen=fun`; `?screens=food,fun` and `?rotate=5` override the rotation.

Recurring events are expanded (DAILY/WEEKLY/MONTHLY/YEARLY, EXDATE, RECURRENCE-ID overrides).

Not yet: keep-alive re-cast in the app (use `spike/watch.py --keepalive` meanwhile), Pi deployment.
