"""Minimal iCalendar (RFC 5545) reader: just what the display needs.

Reads VEVENTs and turns them into per-day data in one explicit timezone:

  {"2026-12-13": {"lunch": "...", "dinner": "...",
                  "events": [{"time": "18:00", "title": "...", "who": ["Alex"]}]}}

- Meals are all-day events titled "L: ..." (lunch) or "D: ..." (dinner). A
  multi-day all-day meal (batch-prepared lunch) counts for every day it covers.
- Recurring events (RRULE: DAILY/WEEKLY/MONTHLY/YEARLY with INTERVAL, COUNT,
  UNTIL, BYDAY, BYMONTHDAY) are expanded inside a date window, honouring
  EXDATE and RECURRENCE-ID overrides. Times recur in their own timezone
  (so DST is respected) and are converted to the display timezone at the end.
- Cancelled events, untitled events and invitations the calendar owner
  declined are skipped.
"""
from __future__ import annotations

import calendar
import datetime as dt
import re
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

MEAL_RE = re.compile(r"^\s*([LD])\s*:\s*(.+)$", re.IGNORECASE)
FUN_RE = re.compile(r"birthday|verjaardag|anniversaire|jarig|party|feest", re.IGNORECASE)
WEEKDAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
UTC = dt.timezone.utc


def fetch(url: str, timeout: float = 15) -> str:
    """Fetch an .ics from an https:// or file:// URL."""
    req = urllib.request.Request(url, headers={"User-Agent": "home-display/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def owner_from_url(url: str):
    """Google secret iCal URLs look like .../calendar/ical/<email>/private-.../basic.ics."""
    m = re.search(r"/ical/([^/]+)/", url)
    return urllib.parse.unquote(m.group(1)).lower() if m else None


def _unfold(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw[:1] in (" ", "\t") and lines:
            lines[-1] += raw[1:]
        elif raw:
            lines.append(raw)
    return lines


def _unescape(v: str) -> str:
    return (v.replace("\\n", "\n").replace("\\N", "\n").replace("\\,", ",")
             .replace("\\;", ";").replace("\\\\", "\\"))


def _split(line: str) -> tuple[str, dict, str]:
    """'DTSTART;TZID=Europe/London:20261213T180000' -> (name, params, value).
    Parameter values may be quoted and contain ':' (e.g. CN="a: b")."""
    i, quoted = 0, False
    while i < len(line):
        c = line[i]
        if c == '"':
            quoted = not quoted
        elif c == ":" and not quoted:
            break
        i += 1
    head, value = line[:i], line[i + 1:]
    name, *params = re.findall(r'(?:[^;"]|"[^"]*")+', head) or [head]
    p = {}
    for item in params:
        k, _, v = item.partition("=")
        p[k.upper()] = v.strip('"')
    return name.upper(), p, value


def _parse_dt(params: dict, value: str, tz: ZoneInfo):
    """A date (all-day) or an aware datetime in its own timezone."""
    value = value.strip()
    if params.get("VALUE") == "DATE" or re.fullmatch(r"\d{8}", value):
        return dt.datetime.strptime(value, "%Y%m%d").date()
    if value.endswith("Z"):
        return dt.datetime.strptime(value[:-1], "%Y%m%dT%H%M%S").replace(tzinfo=UTC)
    d = dt.datetime.strptime(value, "%Y%m%dT%H%M%S")
    try:
        return d.replace(tzinfo=ZoneInfo(params["TZID"]) if params.get("TZID") else tz)
    except Exception:  # unknown TZID: assume display timezone
        return d.replace(tzinfo=tz)


def _key(d) -> str:
    """Comparable identity of an instance start (dates and aware datetimes)."""
    return d.isoformat() if not isinstance(d, dt.datetime) else d.astimezone(UTC).isoformat()


def _as_date(d) -> dt.date:
    return d if not isinstance(d, dt.datetime) else d.date()


# ---------------------------------------------------------------- RRULE

def _add_months(d: dt.date, n: int):
    y, m = divmod(d.month - 1 + n, 12)
    return y + d.year, m + 1


def _nth_weekday(year: int, month: int, n: int, wd: int):
    days = [d for d in range(1, calendar.monthrange(year, month)[1] + 1)
            if dt.date(year, month, d).weekday() == wd]
    try:
        return dt.date(year, month, days[n - 1 if n > 0 else n])
    except IndexError:
        return None


def _occurrence_dates(start: dt.date, rule: dict):
    """Yield candidate dates for the rule, in order, starting at start."""
    freq, interval = rule["FREQ"], int(rule.get("INTERVAL", 1))
    byday = [x for x in rule.get("BYDAY", "").split(",") if x]
    bymonthday = [int(x) for x in rule.get("BYMONTHDAY", "").split(",") if x]
    i = 0
    while True:
        if freq == "DAILY":
            yield start + dt.timedelta(days=i * interval)
        elif freq == "WEEKLY":
            week0 = start - dt.timedelta(days=start.weekday()) + dt.timedelta(weeks=i * interval)
            wds = sorted(WEEKDAYS.index(x[-2:]) for x in byday) if byday else [start.weekday()]
            for wd in wds:
                d = week0 + dt.timedelta(days=wd)
                if d >= start:
                    yield d
        elif freq in ("MONTHLY", "YEARLY"):
            months = interval * (12 if freq == "YEARLY" else 1)
            y, m = _add_months(start, i * months)
            cands = []
            if freq == "MONTHLY" and byday:
                for x in byday:
                    n = int(x[:-2]) if x[:-2] not in ("", "+") else None
                    wd = WEEKDAYS.index(x[-2:])
                    if n is None:  # every such weekday in the month
                        cands += [dt.date(y, m, d) for d in range(1, calendar.monthrange(y, m)[1] + 1)
                                  if dt.date(y, m, d).weekday() == wd]
                    else:
                        cands.append(_nth_weekday(y, m, n, wd))
            else:
                last = calendar.monthrange(y, m)[1]
                for md in bymonthday or [start.day]:
                    md = last + md + 1 if md < 0 else md
                    if 1 <= md <= last:  # e.g. no 31 Feb, no 29 Feb in non-leap years
                        cands.append(dt.date(y, m, md))
            for d in sorted(c for c in cands if c):
                if d >= start:
                    yield d
        else:
            return
        i += 1


def _expand(ev: dict, lo: dt.date, hi: dt.date) -> list:
    """Instance starts of a recurring event that fall in [lo, hi]."""
    rule = dict(p.split("=", 1) for p in ev["rrule"].split(";") if "=" in p)
    start = ev["start"]
    timed = isinstance(start, dt.datetime)
    count = int(rule["COUNT"]) if "COUNT" in rule else None
    until = _parse_dt({}, rule["UNTIL"], start.tzinfo if timed else UTC) if "UNTIL" in rule else None
    out, n = [], 0
    for i, d in enumerate(_occurrence_dates(start.date() if timed else start, rule)):
        if i > 20000:  # safety net for odd rules
            break
        inst = dt.datetime.combine(d, start.timetz()) if timed else d
        if until is not None:
            if (_key(inst) > _key(until)) if timed and isinstance(until, dt.datetime) else (d > _as_date(until)):
                break
        n += 1
        if count is not None and n > count:
            break
        if d > hi:
            break
        if d >= lo - dt.timedelta(days=60) and _key(inst) not in ev["exdates"]:
            out.append(inst)
    return out


# ---------------------------------------------------------------- parsing

def parse_events(text: str, tz: ZoneInfo, window=None, owner=None) -> list[dict]:
    """List of {uid, title, start, end, all_day} with times converted to tz.

    window: (first_date, last_date) to expand recurring events in
            (default: today - 30 days .. today + 90 days).
    owner:  calendar owner's email; invitations they declined are skipped.
    """
    if window is None:
        today = dt.datetime.now(tz).date()
        window = (today - dt.timedelta(days=30), today + dt.timedelta(days=90))
    raw, cur = [], None
    for line in _unfold(text):
        if line == "BEGIN:VEVENT":
            cur = {"exdates": set()}
        elif line == "END:VEVENT":
            if cur is not None and "start" in cur:
                raw.append(cur)
            cur = None
        elif cur is not None:
            name, params, value = _split(line)
            if name == "SUMMARY":
                cur["title"] = _unescape(value).strip()
            elif name == "DESCRIPTION":
                cur["description"] = _unescape(value).strip()
            elif name == "UID":
                cur["uid"] = value.strip()
            elif name == "DTSTART":
                cur["start"] = _parse_dt(params, value, tz)
            elif name == "DTEND":
                cur["end"] = _parse_dt(params, value, tz)
            elif name == "STATUS":
                cur["status"] = value.strip().upper()
            elif name == "RRULE":
                cur["rrule"] = value.strip()
            elif name == "EXDATE":
                for v in value.split(","):
                    cur["exdates"].add(_key(_parse_dt(params, v, tz)))
            elif name == "RECURRENCE-ID":
                cur["recurrence_id"] = _key(_parse_dt(params, value, tz))
            elif name == "ATTENDEE" and owner and value.lower().replace("mailto:", "") == owner:
                cur["declined"] = params.get("PARTSTAT", "").upper() == "DECLINED"

    # instances replaced (or cancelled) by a RECURRENCE-ID override
    overridden = {(e.get("uid"), e["recurrence_id"]) for e in raw if "recurrence_id" in e}

    out = []
    for e in raw:
        start = e["start"]
        all_day = not isinstance(start, dt.datetime)
        end = e.get("end") or (start + dt.timedelta(days=1) if all_day else start)
        length = end - start
        if "rrule" in e and "recurrence_id" not in e:
            starts = [s for s in _expand(e, *window) if (e.get("uid"), _key(s)) not in overridden]
        else:
            starts = [start]
        if e.get("status") == "CANCELLED" or e.get("declined") or not e.get("title"):
            continue
        for s in starts:
            ev = {"uid": e.get("uid"), "title": e["title"], "all_day": all_day,
                  "description": e.get("description", ""),
                  "start": s if all_day else s.astimezone(tz),
                  "end": (s + length) if all_day else (s + length).astimezone(tz)}
            out.append(ev)
    return out


# ---------------------------------------------------------------- per-day view

def _days_covered(e: dict):
    """Dates an event touches. All-day DTEND is exclusive."""
    if e["all_day"]:
        d, last = e["start"], e["end"] - dt.timedelta(days=1)
    else:
        d, last = e["start"].date(), e["end"].date()
        if e["end"] > e["start"] and e["end"].time() == dt.time(0):
            last -= dt.timedelta(days=1)  # ends at midnight: not the next day
    last = max(last, d)
    while d <= last:
        yield d
        d += dt.timedelta(days=1)


URL_RE = re.compile(r"https?://\S+")


def meal_note(desc: str):
    """Short text for a meal from its event description:
    text = first paragraph (URLs removed), meta = a "Serves 4 · 30 mins" style line,
    tip = a line starting with "Tip:". None when there is nothing to show."""
    if not desc:
        return None
    paras = [p.strip() for p in re.split(r"\n\s*\n", desc) if p.strip()]
    lines = [ln.strip() for ln in desc.splitlines() if ln.strip()]
    meta = next((ln for ln in lines if re.search(r"\bserves\b|personnes", ln, re.I)),
                next((ln for ln in lines if len(ln) <= 40 and re.search(r"\bmins?\b|\bminutes\b", ln, re.I)), None))
    tip = next((re.sub(r"^tip\s*:\s*", "", ln, flags=re.I) for ln in lines if re.match(r"tip\s*:", ln, re.I)), None)
    text = None
    for para in paras:
        cleaned = URL_RE.sub("", para).strip()
        if cleaned and cleaned != meta and not re.match(r"tip\s*:", cleaned, re.I) and meta not in cleaned.splitlines():
            text = " ".join(cleaned.split())
            break
    note = {"text": text, "meta": meta, "tip": tip}
    return note if any(note.values()) else None


def _item(e: dict, **kw) -> dict:
    return {**kw, "title": e["title"], "who": list(e.get("who", []))}


def build_days(events: list[dict], first: dt.date, n_days: int) -> dict:
    """Per-day lunch/dinner/events for [first, first + n_days)."""
    days = {}
    for i in range(n_days):
        days[(first + dt.timedelta(days=i)).isoformat()] = {"lunch": None, "dinner": None, "events": [],
                                                            "notes": {"lunch": None, "dinner": None}}
    for e in sorted(events, key=lambda e: (str(e["start"]), e["title"])):
        m = MEAL_RE.match(e["title"])
        for d in _days_covered(e):
            day = days.get(d.isoformat())
            if day is None:
                continue
            if m:
                kind = "lunch" if m.group(1).upper() == "L" else "dinner"
                if day[kind] is None:  # first one wins if two overlap
                    day[kind] = m.group(2).strip()
                    day["notes"][kind] = meal_note(e.get("description", ""))
            elif e["all_day"]:
                day["events"].append(_item(e, time=None))
            else:
                same_day = e["start"].date() == d
                day["events"].append(_item(e, time=e["start"].strftime("%H:%M") if same_day else None))
    for day in days.values():
        day["events"].sort(key=lambda x: (x["time"] is not None, x["time"] or ""))
    return days


def look_ahead(events: list[dict], after: dt.date, until: dt.date, limit: int = 4) -> list[dict]:
    """Non-meal events starting after `after` (i.e. beyond tomorrow), up to `until`."""
    items = []
    for e in events:
        if MEAL_RE.match(e["title"]):
            continue
        sd = _as_date(e["start"])
        if not (after < sd <= until):
            continue
        last = e["end"] - dt.timedelta(days=1) if e["all_day"] else e["end"].date()
        items.append(_item(e, date=sd.isoformat(), time=None if e["all_day"] else e["start"].strftime("%H:%M"),
                           end=last.isoformat() if last > sd else None))
    items.sort(key=lambda i: (i["date"], i["time"] or "", i["title"]))
    return items[:limit]


def is_highlight(e: dict) -> bool:
    """Something to count down to: a title starting with an emoji, a birthday or
    party, or an all-day event of 3+ days (a trip, a holiday)."""
    t = e["title"]
    if MEAL_RE.match(t):
        return False
    emoji = bool(t) and not t[0].isalnum() and ord(t[0]) > 0x2000
    long_all_day = e["all_day"] and (e["end"] - e["start"]).days >= 3
    return emoji or bool(FUN_RE.search(t)) or long_all_day


def highlights(events: list[dict], today: dt.date, until: dt.date, limit: int = 4) -> list[dict]:
    """Upcoming highlights (today included) for the countdown screen."""
    items = [_item(e, date=_as_date(e["start"]).isoformat(),
                   time=None if e["all_day"] else e["start"].strftime("%H:%M"))
             for e in events if is_highlight(e) and today <= _as_date(e["start"]) <= until]
    items.sort(key=lambda i: (i["date"], i["time"] or "", i["title"]))
    return items[:limit]


def merge(sources: list[tuple]) -> list[dict]:
    """Combine events from several calendars: [(who or None, events), ...].
    The same event (same UID and start) in two calendars is kept once, with both people."""
    seen, out = {}, []
    for who, events in sources:
        for e in events:
            k = (e.get("uid") or e["title"], _key(e["start"]))
            if k in seen:
                if who and who not in seen[k]["who"]:
                    seen[k]["who"].append(who)
                continue
            e = {**e, "who": [who] if who else []}
            seen[k] = e
            out.append(e)
    return out
