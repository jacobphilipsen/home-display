# home-display

A kitchen screen that answers "what are we eating tonight?" before anyone asks.

It turns a Google Nest Hub (2nd gen, 1024×600) into an always-on display of today's meals, the household's plans for today and tomorrow, and what's coming up in the next weeks. Everything comes from a shared Google Calendar, so there's nothing new to learn and nothing to tap.

| Today's menu | Today, tomorrow and what's next | Something to look forward to |
|---|---|---|
| ![Lunch and dinner side by side, each with a short description and a tip](docs/screenshots/menu.png) | ![Today's and tomorrow's events in each person's colour, and upcoming plans](docs/screenshots/planning.png) | ![Countdowns to upcoming highlights, a five-day forecast and the moon phase](docs/screenshots/countdown.png) |

*Sample data. The screens take turns every 20 seconds; after 22:00 the display dims and tomorrow moves to the front.*

## Why build it

We plan our meals for the week in a shared calendar, but the answer to "what's for dinner?" sat inside a phone. Commercial family displays exist, but they come with their own hardware, a yearly membership and a fixed layout. We already had a Nest Hub on the kitchen counter showing a clock, so the question became: can we put our own page on it?

## How it works

- **Calendar in.** Meals are all-day events in a Google Calendar, titled `L: …` for lunch and `D: …` for dinner. A batch-cooked lunch can be one event over several days. The event description becomes the note on screen, and a line starting with `Tip:` is shown as a tip. Each person's calendar can be added too, and their events show in their own colour.
- **Page out.** A small Python server (standard library only) reads the calendars through their secret iCal addresses, adds the weather from [Open-Meteo](https://open-meteo.com/), and serves one 1024×600 page that never scrolls.
- **Onto the Hub.** [catt](https://github.com/skorokithakis/catt) casts the page to the Nest Hub. Every cast is a fresh page load, so the page rebuilds itself from the server each time.
- **Meals into the calendar.** A [Claude Code skill](.claude/skills/plan-meals/SKILL.md) turns a pasted week of recipes into correctly formatted calendar events, with notes and tips.

## Try it

No install needed: Python 3.9+ is enough. The example settings use made-up data.

```sh
cp .env.example .env            # MOCK_DATA=true by default
python3 app/server.py
open http://localhost:8080/     # ?screen=food|planning|fun pins a screen, ?time=22:30 fakes the clock
```

To use your own calendars and cast to a Hub, see [`app/README.md`](app/README.md). Tests: `python3 -m unittest discover -s app/tests`.

## How we got here

The project was done in small steps, and each one is written down:

1. **[Existing solutions](docs/existing-solutions.md).** Casting tools, Home Assistant, MagicMirror², hosted dashboards and commercial displays, compared before writing any code.
2. **[Requirements](docs/requirements.md).** What the screen shows and when, settled question by question.
3. **[Casting test](spike/results.md).** Casting a custom page to a Nest Hub isn't officially supported, so the risky part was tested first, on the real device. The page fit perfectly and didn't time out, but one swipe down on the screen ends it. Hence a keep-alive watcher that re-casts within seconds.
4. **[Mockups](docs/mockups/README.md).** Three clickable layouts, picked by looking at them on the screen in the kitchen.
5. **[The app](app/README.md).** The first version, adjusted after living with it for a few days.

## Status and next steps

The first version is in daily testing. Next:

- Run unattended on a Raspberry Pi: the keep-alive built into the app, services that start at boot, and a week-long soak test ([plan](docs/always-on-prompt.md)).
- A panel with the groceries we need urgently.

The biggest risk is outside our control: casting depends on DashCast, an unofficial receiver app. If Google changes that, the same page runs unchanged on a Raspberry Pi with a small screen in kiosk mode.

## License

[MIT](LICENSE)
