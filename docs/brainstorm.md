# Product brainstorm

Working one-liner: **a glanceable kitchen screen that answers "what are we eating today, and what's coming up?" with no taps, and grows into a household dashboard.**

## Open questions

1. **Who looks at it, and when?** (morning lunch check, afternoon dinner prep, Sunday planning?)
2. **Lunch vs dinner:** how are they marked in event titles today (prefix, emoji, two events per day)? Or what convention should we adopt?
3. **Week view:** Mon–Sun, or rolling "today + next 6 days"? (On Saturday a Mon–Sun view mostly shows the past.)
4. **Smart focus by time of day?** Lunch first in the morning, dinner after ~15:00, tomorrow after dinner.
5. **Night (22:00–07:00):** dim dark theme, minimal clock-only, or stop casting and let the Hub show its own clock?
6. **Future panels:** fixed grid, or rotating pages every N seconds?
7. Event details beyond the title (notes, recipe link, who cooks)? Show them?
8. Special event types: eating out, leftovers?
9. Language?
10. Header extras: forecast ("rain this afternoon"), sunrise/sunset?

## Constraints and risks

- **Touch probably doesn't work on cast web pages.** Treat the product as display-only; interaction happens elsewhere (phone, calendar). Verify early.
- The Hub can drop the cast at any time, so the page must render correctly the moment it loads.
- Google may change cast behaviour. Fallback plan: Raspberry Pi + cheap HDMI screen in kiosk mode.

## Future panel ideas

1. Shopping list (Google Tasks / Keep / other?)
2. Household reminders and chores
3. Today's events from other calendars
4. Prep reminders ("defrost chicken"), e.g. from tags in meal event notes
5. Photo or quote for idle hours

## Draft scope

| | v1 (laptop) | v2 (Pi) | Later |
|---|---|---|---|
| Weekly meals, today highlighted | ✅ | | |
| Date / time / weather | ✅ | | |
| Night mode | ✅ | | |
| Keep-alive caster | ✅ | | |
| Smart focus by time of day | ? | | |
| Runs at boot on Pi | | ✅ | |
| Extra panels / page rotation | | | ✅ |
