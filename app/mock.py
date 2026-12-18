"""Made-up calendar (MOCK_DATA=true), relative to today, as iCal text so the
real parser is exercised. Includes a multi-day batch lunch and timed events."""
from __future__ import annotations

import datetime as dt


def ics(today: dt.date) -> str:
    d = lambda n: (today + dt.timedelta(days=n)).strftime("%Y%m%d")  # noqa: E731
    rows = [
        ("L: Chickpea & sweet potato tagine", f"VALUE=DATE:{d(-1)}", f"VALUE=DATE:{d(2)}"),
        ("D: Grilled fish & lemon rice", f"VALUE=DATE:{d(0)}", f"VALUE=DATE:{d(1)}"),
        ("D: Lentil soup & bread", f"VALUE=DATE:{d(1)}", f"VALUE=DATE:{d(2)}"),
        ("Swim lesson", f"TZID=Europe/Paris:{d(0)}T100000", f"TZID=Europe/Paris:{d(0)}T110000"),
        ("Video call with grandma", f"TZID=Europe/Paris:{d(0)}T170000", f"TZID=Europe/Paris:{d(0)}T173000"),
        ("Farmers market", f"TZID=Europe/Paris:{d(1)}T093000", f"TZID=Europe/Paris:{d(1)}T110000"),
        ("Dentist", f"TZID=Europe/Paris:{d(3)}T163000", f"TZID=Europe/Paris:{d(3)}T170000"),
        ("Weekend trip to the coast", f"VALUE=DATE:{d(6)}", f"VALUE=DATE:{d(9)}"),
    ]
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//home-display//mock//EN"]
    for i, (title, start, end) in enumerate(rows):
        out += ["BEGIN:VEVENT", f"UID:mock-{i}", f"SUMMARY:{title}",
                f"DTSTART;{start}", f"DTEND;{end}", "END:VEVENT"]
    out.append("END:VCALENDAR")
    return "\r\n".join(out) + "\r\n"
