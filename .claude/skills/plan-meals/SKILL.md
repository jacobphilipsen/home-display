---
name: plan-meals
description: Add the week's recipes (lunches and dinners) to the Google Calendar "Planning" as all-day "L: …" / "D: …" events, the format the kitchen display reads. Use when the user gives a meal plan, a list of recipes for the week, or says something like "put this week's dinners in the calendar" or "/plan-meals".
---

# Plan meals: weekly recipes into Google Calendar

The kitchen display (see `README.md`, `docs/requirements.md`) reads meals from the
Google Calendar **"Planning"**. This skill writes them in the format the display expects.
It uses the Google Calendar connector tools (`mcp__claude_ai_Google_Calendar__*`).

## Event format (do not deviate)

- One **all-day** event per meal, on the calendar named **Planning**.
- Title: `L: <recipe>` for lunch, `D: <recipe>` for dinner. Exactly one prefix, then a space.
- A **batch-prepared lunch** that covers several days is **one multi-day all-day event**
  (start on the first day, end the day after the last day), not one copy per day.
- Recipe link, servings or notes go in the **description**, never in the title.
- Make the description fun and punchy, in this order, separated by blank lines:
  1. The recipe's own intro or blurb (e.g. "Crunchy, punchy and packed with plant
     power…"), copied from the pasted page, plus one fitting emoji. If there is no
     blurb, write one or two short, lively lines yourself.
  2. Optional: one practical tip that matters for the plan, taken from the recipe
     (e.g. "Keep the dressing separate" for a batch lunch).
  3. `Serves N · X mins`, if known, and then the recipe URL on its own line.
- Keep the user's wording and language for the recipe name. Trim filler such as
  "Dinner:", "Monday –" or "recipe for". Short titles read better on the display.

## Steps

1. **Read the input.** The user may paste a day-by-day plan ("Mon: lasagne, Tue: …"),
   a plain list of recipes, links, or a mix. For each meal work out: the date(s), lunch or
   dinner, the title, and an optional link or note.
   - No meal type given → treat it as **dinner**.
   - Recipes with no day → spread them over the free dinner slots in order, and say so
     in the preview so the user can move them.
   - A URL with no name → use the recipe name from the link's slug, and keep the URL in the description.

2. **Pick the week.** Use the dates the user gave. If they only named weekdays: from
   Monday to Thursday use the current week (Mon–Sun); from Friday to Sunday use **next**
   week. Always show the actual dates in the preview.

3. **Find the calendar.** Call `list_calendars` and use the calendar whose name is
   exactly `Planning`. If there is none, stop and ask. Do not fall back to the primary
   calendar. Do not write the calendar ID into any repo file (CLAUDE.md: no device or
   calendar details in git).

4. **Check what is already there.** Call `list_events` on that calendar from the first
   day 00:00:00 to the day after the last day 00:00:00. An existing `L:` or `D:` event on
   the same day and of the same type is a **clash**.
   - Same title (case-insensitive) → skip it. It is already planned.
   - Different title → by default leave the old event and skip the new one, and list it
     in the preview as a clash. Replace it only if the user says so. To replace,
     `update_event` the summary and description. Do not delete and re-create the event.

5. **Preview and confirm once.** Show a compact table, then ask one question before writing:

   | Day | Meal | Title | Note |
   |---|---|---|---|
   | Mon 14 Dec | Dinner | D: Lasagne | new |
   | Tue 15 – Thu 17 Dec | Lunch | L: Chickpea tagine | new, 3 days |
   | Wed 16 Dec | Dinner | D: Fish tacos | clash: "D: Pizza" exists, skipping |

6. **Create the events.** For each new meal call `create_event` with:
   - `calendarId`: the Planning calendar ID
   - `summary`: `L: …` or `D: …`
   - `allDay`: `true`
   - `startTime`: `YYYY-MM-DDT00:00:00` on the first day
   - `endTime`: `YYYY-MM-DDT00:00:00` on the day **after** the last day
   - `description`: as described under "Event format" (blurb, tip, serves/time, link)
   - `availability`: `AVAILABILITY_FREE` (meals should not block the calendar)
   - `useDefaultReminders`: `false` (no reminders)
   - `notificationLevel`: `NONE`
   - Leave `timeZone` unset unless the user named one.

7. **Report.** List what was created, skipped and replaced. If any call failed, name it
   and do not claim success for it.

## Don'ts

- Don't add attendees, Meet links or colours.
- Don't touch events that lack an `L:`/`D:` prefix.
- Don't write anything before the user has confirmed the preview.
