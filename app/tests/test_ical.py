"""Run: /usr/bin/python3 -m unittest discover -s app/tests"""
import datetime as dt
import pathlib
import sys
import unittest
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import ical  # noqa: E402
import mock  # noqa: E402

TZ = ZoneInfo("Europe/Paris")
D = dt.date

ICS = "\r\n".join([
    "BEGIN:VCALENDAR",
    "BEGIN:VEVENT", "DTSTART;VALUE=DATE:20261214", "DTEND;VALUE=DATE:20261216",
    "SUMMARY:L: Super Nutty Salad", "END:VEVENT",
    "BEGIN:VEVENT", "DTSTART;VALUE=DATE:20261214", "DTEND;VALUE=DATE:20261215",
    "SUMMARY:D: Saucy Aubergine", "  Rigatoni", "END:VEVENT",           # folded line
    "BEGIN:VEVENT", "DTSTART:20261214T170000Z", "DTEND:20261214T180000Z",
    "SUMMARY:Call\\, then tea", "END:VEVENT",                           # UTC + escaped comma
    "BEGIN:VEVENT", "DTSTART;TZID=Europe/London:20261214T200000",
    "DTEND;TZID=Europe/London:20261214T210000", "SUMMARY:Late one", "END:VEVENT",
    "BEGIN:VEVENT", "DTSTART;VALUE=DATE:20261214", "SUMMARY:D: Gone", "STATUS:CANCELLED", "END:VEVENT",
    "BEGIN:VEVENT", "DTSTART;VALUE=DATE:20261219", "DTEND;VALUE=DATE:20261222",
    "SUMMARY:Trip to the mountains", "END:VEVENT",
    "END:VCALENDAR", ""])


class ParseTest(unittest.TestCase):
    def setUp(self):
        self.ev = ical.merge([(None, ical.parse_events(ICS, TZ))])
        self.days = ical.build_days(self.ev, D(2026, 12, 13), 4)

    def test_batch_lunch_covers_each_day_and_end_is_exclusive(self):
        self.assertEqual(self.days["2026-12-14"]["lunch"], "Super Nutty Salad")
        self.assertEqual(self.days["2026-12-15"]["lunch"], "Super Nutty Salad")
        self.assertIsNone(self.days["2026-12-16"]["lunch"])

    def test_folded_title_and_prefix_stripped_cancelled_skipped(self):
        self.assertEqual(self.days["2026-12-14"]["dinner"], "Saucy Aubergine Rigatoni")

    def test_timed_events_converted_to_display_tz(self):
        ev = self.days["2026-12-14"]["events"]
        # expected times come from tzdata (offsets change over the years)
        utc = dt.datetime(2026, 12, 14, 17, tzinfo=dt.timezone.utc).astimezone(TZ)
        bru = dt.datetime(2026, 12, 14, 20, tzinfo=ZoneInfo("Europe/London")).astimezone(TZ)
        self.assertEqual(ev, [{"time": utc.strftime("%H:%M"), "title": "Call, then tea", "who": []},
                              {"time": bru.strftime("%H:%M"), "title": "Late one", "who": []}])

    def test_look_ahead_skips_meals_and_near_days(self):
        a = ical.look_ahead(self.ev, D(2026, 12, 14), D(2027, 2, 1))
        self.assertEqual(a, [{"date": "2026-12-19", "time": None, "end": "2026-12-21", "title": "Trip to the mountains", "who": []}])

    def test_mock_parses(self):
        days = ical.build_days(ical.parse_events(mock.ics(D(2026, 12, 12)), TZ), D(2026, 12, 12), 2)
        self.assertEqual(days["2026-12-12"]["lunch"], "Chickpea & sweet potato tagine")
        self.assertEqual(len(days["2026-12-12"]["events"]), 2)


def cal(*events):
    out = ["BEGIN:VCALENDAR"]
    for e in events:
        out += ["BEGIN:VEVENT", *e, "END:VEVENT"]
    return "\r\n".join(out + ["END:VCALENDAR", ""])


WINDOW = (D(2026, 12, 1), D(2027, 3, 31))


def starts(ev, title):
    return [e["start"].isoformat() if isinstance(e["start"], dt.date) and not isinstance(e["start"], dt.datetime)
            else e["start"].strftime("%Y-%m-%d %H:%M") for e in ev if e["title"] == title]


class RecurTest(unittest.TestCase):
    def test_yearly_birthday_all_day(self):
        ev = ical.parse_events(cal(["UID:b", "SUMMARY:Grandma's birthday", "DTSTART;VALUE=DATE:20101215",
                                    "DTEND;VALUE=DATE:20101216", "RRULE:FREQ=YEARLY"]), TZ, WINDOW)
        self.assertEqual(starts(ev, "Grandma's birthday"), ["2026-12-15"])

    def test_weekly_byday_exdate_and_override(self):
        ev = ical.parse_events(cal(
            ["UID:w", "SUMMARY:Swimming", "DTSTART;TZID=Europe/Paris:20261201T183000",
             "DTEND;TZID=Europe/Paris:20261201T193000", "RRULE:FREQ=WEEKLY;BYDAY=TU,TH;UNTIL=20261218T000000Z",
             "EXDATE;TZID=Europe/Paris:20261208T183000"],
            ["UID:w", "SUMMARY:Swimming", "RECURRENCE-ID;TZID=Europe/Paris:20261210T183000",
             "DTSTART;TZID=Europe/Paris:20261210T200000", "DTEND;TZID=Europe/Paris:20261210T210000"],
            ["UID:w", "SUMMARY:Swimming", "RECURRENCE-ID;TZID=Europe/Paris:20261215T183000",
             "DTSTART;TZID=Europe/Paris:20261215T183000", "STATUS:CANCELLED"],
        ), TZ, WINDOW)
        self.assertEqual(sorted(starts(ev, "Swimming")), ["2026-12-01 18:30", "2026-12-03 18:30", "2026-12-10 20:00",
                                                        "2026-12-17 18:30"])

    def test_count_and_monthly_nth_weekday(self):
        ev = ical.parse_events(cal(["UID:m", "SUMMARY:Book club", "DTSTART;TZID=Europe/Paris:20261208T190000",
                                    "RRULE:FREQ=MONTHLY;BYDAY=2TU;COUNT=3"]), TZ, WINDOW)
        self.assertEqual(starts(ev, "Book club"), ["2026-12-08 19:00", "2027-01-12 19:00", "2027-02-09 19:00"])

    def test_declined_untitled_skipped(self):
        text = cal(["UID:g", "SUMMARY:Golf", "DTSTART:20261213T130000Z",
                    'ATTENDEE;CN="Alex: me";PARTSTAT=DECLINED:mailto:alex@example.com',
                    "ATTENDEE;PARTSTAT=ACCEPTED:mailto:sam@example.com"],
                   ["UID:x", "DTSTART:20261224T103000Z"])
        self.assertEqual(ical.parse_events(text, TZ, WINDOW, owner="alex@example.com"), [])
        self.assertEqual(len(ical.parse_events(text, TZ, WINDOW, owner="sam@example.com")), 1)

    def test_owner_from_google_url(self):
        self.assertEqual(ical.owner_from_url(
            "https://calendar.google.com/calendar/ical/someone%40gmail.com/private-abc/basic.ics"), "someone@gmail.com")

    def test_shared_event_merged_with_both_people(self):
        shared = cal(["UID:k", "SUMMARY:Christmas with the kids", "DTSTART:20261227T120000Z", "DTEND:20261227T170000Z"])
        ev = ical.merge([("Alex", ical.parse_events(shared, TZ, WINDOW)),
                         ("Sam", ical.parse_events(shared, TZ, WINDOW))])
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]["who"], ["Alex", "Sam"])


class HighlightTest(unittest.TestCase):
    def test_emoji_birthday_and_trip_are_highlights_meals_and_chores_not(self):
        text = cal(["UID:1", "SUMMARY:\u2708\ufe0f Flight to Lisbon", "DTSTART:20261223T190000Z"],
                   ["UID:2", "SUMMARY:Grandma's birthday", "DTSTART;VALUE=DATE:20261215"],
                   ["UID:3", "SUMMARY:Trip to the mountains", "DTSTART;VALUE=DATE:20261219", "DTEND;VALUE=DATE:20261222"],
                   ["UID:4", "SUMMARY:Dentist", "DTSTART:20261216T090000Z"],
                   ["UID:5", "SUMMARY:L: Salad", "DTSTART;VALUE=DATE:20261214", "DTEND;VALUE=DATE:20261218"])
        h = ical.highlights(ical.merge([(None, ical.parse_events(text, TZ, WINDOW))]), D(2026, 12, 13), D(2027, 3, 1))
        self.assertEqual([i["title"] for i in h], ["Grandma's birthday", "Trip to the mountains", "\u2708\ufe0f Flight to Lisbon"])


class MealNoteTest(unittest.TestCase):
    def test_blurb_meta_tip_and_url_dropped(self):
        desc = ("Crunchy and punchy, a brilliant make-ahead lunch.\n\nTip: keep the dressing separate.\n\n"
                "Serves 4 \u00b7 30 mins\nhttps://www.mob.co.uk/recipes/super-nutty-salad")
        self.assertEqual(ical.meal_note(desc), {"text": "Crunchy and punchy, a brilliant make-ahead lunch.",
                                                "meta": "Serves 4 \u00b7 30 mins", "tip": "keep the dressing separate."})

    def test_note_reaches_the_day(self):
        text = cal(["UID:n", "SUMMARY:D: Bowl", "DTSTART;VALUE=DATE:20261213", "DTEND;VALUE=DATE:20261214",
                    "DESCRIPTION:Big flavour\\, loads of crunch.\\n\\nServes 4 \u00b7 30 mins"])
        days = ical.build_days(ical.merge([(None, ical.parse_events(text, TZ, WINDOW))]), D(2026, 12, 13), 1)
        self.assertEqual(days["2026-12-13"]["notes"]["dinner"]["text"], "Big flavour, loads of crunch.")
        self.assertIsNone(days["2026-12-13"]["notes"]["lunch"])

    def test_blurb_mentioning_minutes_is_not_meta(self):
        desc = "On the table in just 10 minutes. Quick and healthy.\n\nServes 2 \u00b7 10 mins"
        n = ical.meal_note(desc)
        self.assertEqual((n["text"], n["meta"]), ("On the table in just 10 minutes. Quick and healthy.", "Serves 2 \u00b7 10 mins"))

    def test_no_description(self):
        self.assertIsNone(ical.meal_note(""))


if __name__ == "__main__":
    unittest.main()
