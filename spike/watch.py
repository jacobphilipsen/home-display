"""Poll the Hub's cast status every 5 s and log it (watch.log).

  .venv/bin/python watch.py               # experiment 2: observe only
  .venv/bin/python watch.py --keepalive   # experiment 3: re-cast when our app is gone

Every poll logs one line: app, display name, status text, stand-by flag.
State changes are also logged the moment the Hub pushes them (CHANGE lines),
and when our DashCast session ends a SESSION-END line gives its lifetime.

With --keepalive the script re-casts (same `catt cast_site` as the baseline)
only after our app has been gone for --grace seconds, then logs how long the
re-cast took until DashCast was running again.
"""
import argparse
import signal
import subprocess
import sys
import threading
import time

import pychromecast
from pychromecast.config import APP_DASHCAST

from common import HERE, Log, load_env

log = Log("watch.log")


def fmt(secs):
    secs = int(secs)
    return f"{secs // 60}m{secs % 60:02d}s"


class Watcher:
    def __init__(self, cast, url, keepalive, grace):
        self.cast, self.url, self.keepalive, self.grace = cast, url, keepalive, grace
        self.last_key = None
        self.ours_since = None      # when our DashCast session started (as observed)
        self.gone_since = None      # when our app was first seen missing
        self.recast_started = None
        self.recasts = 0
        self.lifetimes = []
        self.lock = threading.Lock()

    # pychromecast status listener: called on push updates
    def new_cast_status(self, status):
        self.check(status, source="push")

    def new_connection_status(self, status):
        log(f"CONN  {status.status} {getattr(status, 'address', '')}")

    def describe(self, s):
        if s is None:
            return ("<none>", "", "", None)
        return (s.app_id or "<none>", s.display_name or "", s.status_text or "", s.is_stand_by)

    def check(self, s, source):
        with self.lock:
            app, name, text, standby = self.describe(s)
            key = (app, name, text, standby)
            ours = app == APP_DASHCAST
            now = time.time()
            line = f"app={app} name={name!r} status={text!r} standby={standby}"
            if key != self.last_key:
                log(f"CHANGE ({source}) {line}")
                self.last_key = key
            elif source == "poll":
                log(f"POLL  {line}")

            if ours:
                if self.ours_since is None:
                    self.ours_since = now
                    extra = ""
                    if self.recast_started:
                        extra = f"  recast gap: our app back {now - self.recast_started:.1f}s after recast started"
                        if self.gone_since:
                            extra += f", {now - self.gone_since:.1f}s after it was first seen gone"
                    log(f"SESSION-START DashCast running{extra}")
                    self.recast_started = None
                self.gone_since = None
            else:
                if self.ours_since is not None:
                    life = now - self.ours_since
                    self.lifetimes.append(life)
                    log(f"SESSION-END our app replaced by {name!r} ({app}) after {fmt(life)}  "
                        f"[lifetimes so far: {', '.join(fmt(x) for x in self.lifetimes)}]")
                    self.ours_since = None
                if self.gone_since is None:
                    self.gone_since = now
                if (self.keepalive and self.recast_started is None
                        and now - self.gone_since >= self.grace):
                    self.recast_started = now
                    threading.Thread(target=self.recast, daemon=True).start()

    def recast(self):
        self.recasts += 1
        log(f"RECAST #{self.recasts} -> {self.url}")
        t0 = time.time()
        try:
            r = subprocess.run(
                [str(HERE / ".venv/bin/catt"), "-d", self.cast.cast_info.host, "cast_site", self.url],
                capture_output=True, text=True, timeout=60,
            )
            out = (r.stdout + r.stderr).strip().replace("\n", " | ")
            log(f"RECAST #{self.recasts} catt exit={r.returncode} in {time.time() - t0:.1f}s  {out}")
        except Exception as e:  # noqa: BLE001
            log(f"RECAST #{self.recasts} FAILED: {e!r}")
        # if it did not come back, allow another attempt after the grace period
        time.sleep(max(self.grace, 15))
        with self.lock:
            if self.ours_since is None:
                log(f"RECAST #{self.recasts} our app still not running; will retry")
                self.recast_started = None
                self.gone_since = time.time()


def main():
    env = load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--keepalive", action="store_true", help="re-cast when our app is gone")
    ap.add_argument("--grace", type=float, default=5, help="seconds our app must be gone before re-cast")
    ap.add_argument("--interval", type=float, default=5)
    ap.add_argument("--url", default=f"http://{env.get('LAN_IP')}:{env['PORT']}/",
                    help="page to (re)cast, e.g. add ?ka=1 or ?theme=night")
    args = ap.parse_args()
    # stop cleanly (with summary) on SIGTERM too; background jobs ignore SIGINT
    def on_term(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, on_term)

    host = env.get("HUB_HOST")
    if not host:
        sys.exit("HUB_HOST missing in spike/.env")
    cast = pychromecast.get_chromecast_from_host((host, 8009, None, None, None), tries=3, timeout=10)
    cast.wait(timeout=15)
    w = Watcher(cast, args.url, args.keepalive, args.grace)
    cast.register_status_listener(w)
    cast.register_connection_listener(w)
    log(f"WATCH start host={host} keepalive={args.keepalive} grace={args.grace}s url={args.url}")
    try:
        while True:
            try:
                cast.socket_client.receiver_controller.update_status()
            except Exception as e:  # noqa: BLE001
                log(f"POLL-ERR {e!r}")
            time.sleep(0.5)  # let the reply arrive
            w.check(cast.status, source="poll")
            time.sleep(args.interval - 0.5)
    except KeyboardInterrupt:
        lt = ", ".join(fmt(x) for x in w.lifetimes) or "none completed"
        log(f"WATCH stop  recasts={w.recasts}  session lifetimes: {lt}")
        cast.disconnect()


if __name__ == "__main__":
    main()
