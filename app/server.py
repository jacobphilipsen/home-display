"""Kitchen display server (first preview). Python 3.9+, stdlib only.

  /              -> static/index.html (1024x600 page, Layout B)
  /api/display   -> JSON: today, per-day meals/events, look-ahead, weather, people
  /api/version   -> newest mtime under static/ (the page reloads when it changes)

Config comes from the repo-root .env (see .env.example). ICAL_URL is the
"Planning" calendar (meals), EVENTS_ICAL_URL an optional big-events calendar,
and every CAL_<NAME>=<url> a person's calendar (events tagged with <Name>).
Calendars are read
from their iCal URLs (https:// or file://) and cached for REFRESH_MIN minutes;
if a fetch fails the last good data is kept and marked stale.

Run:  /usr/bin/python3 app/server.py
(On macOS use /usr/bin/python3: the firewall already allows it, see spike/results.md.)
"""
from __future__ import annotations

import datetime as dt
import http.server
import json
import os
import pathlib
import sys
import threading
import time
import urllib.parse
from zoneinfo import ZoneInfo

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ical  # noqa: E402
import mock  # noqa: E402
import weather  # noqa: E402

ROOT = HERE.parent
STATIC = HERE / "static"


def load_env() -> dict:
    env = {}
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    env.update({k: v for k, v in os.environ.items() if k in env or k in DEFAULTS})
    for k, v in DEFAULTS.items():
        env.setdefault(k, v)
        if env[k] == "":
            env[k] = v
    return env


DEFAULTS = {
    "ICAL_URL": "", "EVENTS_ICAL_URL": "", "PORT": "8080", "HOST_LAN_IP": "",
    "LATITUDE": "48.8566", "LONGITUDE": "2.3522", "TIMEZONE": "Europe/Paris",
    "MOCK_DATA": "false", "REFRESH_MIN": "5",
    # Screens to rotate through (classic = the single Layout B screen), and seconds per screen
    "SCREENS": "classic", "ROTATE_SEC": "20",
}
ENV = load_env()
TZ = ZoneInfo(ENV["TIMEZONE"])
MOCK = ENV["MOCK_DATA"].lower() in ("1", "true", "yes")
REFRESH = float(ENV["REFRESH_MIN"]) * 60


def log(msg: str) -> None:
    print(f"{dt.datetime.now().isoformat(timespec='seconds')}  {msg}", flush=True)


class Source:
    """One calendar, fetched at most every REFRESH seconds; keeps last good data."""

    def __init__(self, name: str, url: str, who=None):
        self.name, self.url, self.who = name, url, who
        self.owner = ical.owner_from_url(url)
        self.events: list = []
        self.fetched = 0.0
        self.error = None
        self.lock = threading.Lock()

    def get(self):
        with self.lock:
            if time.time() - self.fetched >= REFRESH:
                try:
                    self.events = ical.parse_events(ical.fetch(self.url), TZ, owner=self.owner)
                    self.error = None
                    log(f"FETCH {self.name}: {len(self.events)} events")
                except Exception as e:  # keep last good data
                    self.error = f"{type(e).__name__}: {e}"
                    log(f"FETCH {self.name} failed: {self.error}")
                self.fetched = time.time()
            return self.events, self.error


SOURCES = [Source(n, u) for n, u in (("planning", ENV["ICAL_URL"]), ("events", ENV["EVENTS_ICAL_URL"])) if u]
# People, in .env order: CAL_ALEX=<url> -> "Alex". Their order picks the text colour.
PEOPLE = [k[4:].replace("_", " ").title() for k in ENV if k.startswith("CAL_") and ENV[k]]
SOURCES += [Source(n.lower(), ENV["CAL_" + n.upper().replace(" ", "_")], who=n) for n in PEOPLE]


def display_data() -> dict:
    now = dt.datetime.now(TZ)
    today = now.date()
    if MOCK:
        events, errors = ical.merge([(None, ical.parse_events(mock.ics(today), TZ))]), []
    else:
        parts, errors = [], []
        for s in SOURCES:
            evs, err = s.get()
            parts.append((s.who, evs))
            if err:
                errors.append(f"{s.name}: {err}")
        events = ical.merge(parts)
    return {
        "generated": now.isoformat(timespec="seconds"),
        "timezone": ENV["TIMEZONE"],
        "today": today.isoformat(),
        "source": "mock" if MOCK else (",".join(s.name for s in SOURCES) or "none"),
        "errors": errors,
        "days": ical.build_days(events, today - dt.timedelta(days=1), 9),
        "ahead": ical.look_ahead(events, today + dt.timedelta(days=1), today + dt.timedelta(days=60), limit=8),
        "highlights": ical.highlights(events, today, today + dt.timedelta(days=90)),
        "screens": [x.strip() for x in ENV["SCREENS"].split(",") if x.strip()],
        "rotate": float(ENV["ROTATE_SEC"]),
        "people": [{"name": n, "initial": n[:1].upper()} for n in PEOPLE],
        "weather": weather.get(ENV["LATITUDE"], ENV["LONGITUDE"], ENV["TIMEZONE"]),
    }


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(STATIC), **kw)

    def log_message(self, fmt, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        client = self.client_address[0]
        if path == "/api/display":
            body = json.dumps(display_data(), ensure_ascii=False).encode()
            log(f"API   {client}  {self.headers.get('User-Agent', '')[:60]}")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/api/version":
            # newest mtime under static/: the page polls this and reloads when it changes
            v = max(p.stat().st_mtime for p in STATIC.rglob("*") if p.is_file())
            body = json.dumps({"version": v}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/":
            log(f"PAGE  {client}  {self.headers.get('User-Agent', '')[:60]}")
        return super().do_GET()


if __name__ == "__main__":
    port = int(ENV["PORT"])
    srv = http.server.ThreadingHTTPServer(("0.0.0.0", port), Handler)
    lan = ENV["HOST_LAN_IP"] or "<lan-ip>"
    log(f"SERVER on :{port}  data={'mock' if MOCK else [s.name for s in SOURCES] or 'none'}  "
        f"cast URL: http://{lan}:{port}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        log("SERVER stop")
