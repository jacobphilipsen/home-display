# Layout mockups (discovery)

`index.html` is a static, self-contained mockup of the kitchen display: plain HTML/CSS/JS, no build, no external fonts or CDNs, mock data inline. It is for settling open requirements by looking, **not** the app.

**Preview:** open `index.html` directly in a browser (`open docs/mockups/index.html`). The 1024×600 "screen" is at the top left. Below it, a control bar switches every variant and has a "Decide by looking" list. Add `chrome=0` to hide the control bar, e.g. for screenshots.

- Screen: exactly 1024×600 with `overflow: hidden`, so it never scrolls. A built-in fit check outlines any panel or header that doesn't fit in red and reports it in the control bar. All the variants listed below pass.
- **Time:** every time and date uses one explicit timezone, **Europe/Paris (UTC+1)**. Dates are formatted with `Intl.DateTimeFormat({ timeZone })`, never the machine's local zone (the laptop is UTC, the Hub is UTC+1). The clock is simulated with `?time=HH:MM` (default 12:10, or 22:30 at night); `?time=now` uses the real current time in that zone. "Today" is fixed at Sat 12 Dec 2026.
- **Mock data:** the batch lunch "L: Chickpea & sweet potato tagine" is **one multi-day event** (Fri 11 to Sun 13). Dinners are "D: …". There are 3 events today, 2 tomorrow and 3 look-ahead items. Meal titles are deliberately long to stress-test wrapping. The `L:`/`D:` prefix is stripped on screen and replaced by a coloured LUNCH/DINNER label.
- **Header extras** (sunrise/sunset) use **made-up values**, not real astronomical data. The weather (19°, 21°/9°) is a placeholder too.

## Variants

| Switch | Values | Default |
|---|---|---|
| `layout` | `a` two columns (today / tomorrow) + look-ahead strip · `b` today large + side panel (tomorrow, look-ahead) · `c` smart focus | `a` |
| `time` | `HH:MM` or `now` | `12:10` |
| `theme` | `day` (dark) · `light` · `night` (dim) | `day` |
| `night` | `clock` = clock-only night screen | — |
| `batch` | `marked` ("day 2 of 3" badge) · `plain` | `marked` |
| `extras` | `none` · `sun` (weather is always shown) | `none` |
| `past` | `hide` · `dim` (today's events that are over) | `hide` |
| `chrome` | `0` hides the control bar | — |

Layout B swaps from 22:00 (decision M): tomorrow takes the large panel, and the side panel keeps only what's left of today, plus the look-ahead.

Smart focus (C): before 14:00 the main panel shows today's **lunch**, 14:00–20:00 today's **dinner**, and from 20:00 **tomorrow**. A "Next up" rail holds the rest (max 4 items).

### Index (click through)

Layouts
- [A: two columns](index.html?layout=a) · [A at 08:00, all events](index.html?layout=a&time=08:00)
- [B: today large](index.html?layout=b) · [B at 08:00](index.html?layout=b&time=08:00)
- [C at 08:00](index.html?layout=c&time=08:00) · [C at 12:10, lunch](index.html?layout=c) · [C at 16:00, dinner](index.html?layout=c&time=16:00) · [C at 21:00, tomorrow](index.html?layout=c&time=21:00)

D: batch lunch
- [A marked](index.html?layout=a&batch=marked) vs [A plain](index.html?layout=a&batch=plain)
- [B marked](index.html?layout=b&batch=marked) vs [B plain](index.html?layout=b&batch=plain)
- [C 21:00 marked](index.html?layout=c&time=21:00) vs [C 21:00 plain](index.html?layout=c&time=21:00&batch=plain)

M: evening swap in B
- [B 21:30](index.html?layout=b&batch=plain&past=dim&time=21:30) vs [B 22:30](index.html?layout=b&batch=plain&past=dim&time=22:30) · [B 22:30 dim (the actual night view)](index.html?layout=b&batch=plain&past=dim&time=22:30&theme=night)

Light vs dark (N)
- [B dark, as picked](index.html?layout=b&batch=plain&past=dim) vs [B light, as picked](index.html?layout=b&batch=plain&past=dim&theme=light)
- [A light](index.html?layout=a&theme=light) · [C light](index.html?layout=c&theme=light)

E: night
- [A dim](index.html?layout=a&theme=night) · [B dim](index.html?layout=b&theme=night) · [C dim](index.html?layout=c&theme=night)
- [Clock only](index.html?night=clock&time=23:00)
- "Stop casting" can't be mocked up: the Hub falls back to its own ambient clock or photos.

G: header extras
- [Weather only](index.html?layout=a) · [+ sunrise/sunset](index.html?layout=a&extras=sun)

J: past events (new)
- [Hidden at 18:00](index.html?layout=a&time=18:00) vs [Dimmed at 18:00](index.html?layout=a&time=18:00&past=dim)

## Font sizes

The spike found 24px readable from the kitchen spot. **24px is the floor**, used only for small labels; the main content is much bigger.

| Element | A | B | C |
|---|---|---|---|
| Header clock | 56px bold | 56px | 56px |
| Header date | 30px (26px with extras) | same | same |
| Weather temperature / range | 44px / 24px | same | same |
| Header extras | 26px (24px when both) | same | same |
| Day heading ("TODAY") | 26px | today 30px, side 24px | 30px (tomorrow mode) |
| LUNCH / DINNER label, batch badge | 24px | today 26px, side 24px | 30px / 28px badge |
| **Meal title** | **38px** | **today 52px**, side 30px (1 line) | **hero 84px** (60px in tomorrow mode) |
| Events | 28px | today 30px, side 26px | 32px (tomorrow mode) |
| Look-ahead | date 24px, title 30px | 26px | label 24px, title 28px |
| Night clock-only | — | — | 220px clock, 40px date |

Fonts: the system stack (`system-ui, -apple-system, "Segoe UI", Roboto, …`). The Hub will most likely render Roboto, so widths may differ slightly from a Mac preview; check the fit there before building.

Colours: day uses near-white #f5f5f0 on #0b0d10, lunch amber, dinner blue, event times green. Light uses near-black #14161a on white panels over a warm #ece8df background, with darker accents (amber #a85700, blue #0a5fa3, green #2f6f0e). Night uses warm grey #8e8678 on pure black, with all accents dimmed.
