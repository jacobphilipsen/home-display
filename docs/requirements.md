# Product requirements (draft, being agreed)

Goal: a small, **fully customisable** household dashboard that is glanceable and display-only. Hardware is open: the owned Nest Hub first, with a Pi + small screen or e-ink as later options (see `existing-solutions.md`). The page is built as a plain 1024×600 web page so the display can change without rework.

## Agreed

1. **Focus on today and tomorrow.** The main view is today + tomorrow, in large type. No week grid.
2. **Look-ahead for big events.** A second, smaller area (or separate view) for the "big lines" coming up beyond tomorrow, e.g. evening events, trips, appointments. "Today + tomorrow + one more" is the working idea.
3. **Two data types in v1:**
   - **Calendar events** from Google Calendar (e.g. an evening event).
   - **Meals:** what is for lunch and for dinner.
4. **Data sources are pluggable.** v1 uses Google Calendar only; the code keeps a source interface so others can be added.
5. **Later panel: urgent groceries** (items to buy soon). The list lives in **Apple Reminders** today.
6. **Meals** live in the existing Google Calendar "Planning" as **two all-day events per day** (lunch, dinner). Lunches are often batch-prepared, so one lunch may cover several days.
7. **Big events** come from a **separate Google Calendar** (its own secret iCal URL).
8. **Future enhancement:** Tandoor or Mealie as a meal and shopping-list source.
9. **Display-only.** No touch input assumed.
10. **Layout B** (from the mockups in `docs/mockups/`, picked 2026-12-12): today large on the left, with tomorrow and the look-ahead in a smaller side panel. Batch lunches are shown **plain**, with no "day 2 of 3" marker. Today's events that are over stay visible but **dimmed**. From **22:00**, tomorrow takes the large panel. Long titles may be cut to one line in the side panel.

## Open

| # | Question | Leaning |
|---|---|---|
| B | **Groceries in Apple Reminders:** as far as I know there is no simple server-side way to read it (iCloud Reminders isn't exposed like a calendar; unverified). Options: an iPhone Shortcut that pushes the list to our server, a different app with an API, or Tandoor/Mealie later. | Decide before building that panel; not v1 |
| D | Lunch and dinner are marked by title prefix: **"L: ..."** and **"D: ..."** (agreed). Still open: how a batch-prepared lunch appears (same event repeated each day, or one multi-day event). **Display decided:** plain, no day marker (see 10). | Handle both in the data |
| E | Night behaviour (22:00-07:00): dim theme, clock only, or stop casting. | **Decided: dim theme** of the normal layout (not clock only) |
| F | ~~Language~~ **English** (agreed). | |
| G | Header extras: weather (Open-Meteo), sunrise/sunset. | **Decided: weather only** in v1 (no sunrise/sunset) |
| H | Event details beyond the title (notes, recipe link, who cooks). | **Decided (2026-12-13): meals show a short note** from the event description (blurb and tip; no "Serves · mins" line) on the menu screens; other events stay title only; no links |
| J | Past events today: hide or dim. | **Decided: dim** (see 10) |
| K | Long meal titles are cut to one line in B's side panel ("Chickpea & sweet…"). Accept, or keep calendar titles short? | **Decided: accept** |
| M | In the evening, B's large panel still shows a finished day. Swap so tomorrow becomes the large panel? | **Decided: swap from 22:00** |
| N | Day theme: dark or light (`?theme=light` in the mockup)? | **Decided: light** (changed from dark on 2026-12-13, after the first preview on the Hub) |
| O | **Screen rotation** (raised 2026-12-13: one screen felt crowded once two personal calendars were added). Prototype: Today's menu / Tomorrow's menu / Planning / Fun, 20 s each, header fixed (no screen names). Rest-of-week menu dropped. Still open: rotate at all or keep one screen, interval, time-of-day weighting (e.g. Food around meals), what "Fun" holds. | Try the prototype on the Hub for a few days |
| I | Hardware for v1: Nest Hub only, or buy a Pi + screen in parallel. | Nest Hub first |

## Not in v1

Grocery panel, photos, touch interaction, recipe links.
