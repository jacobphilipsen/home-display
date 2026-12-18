"""Tiny spike server: serves page/, logs every request with a timestamp.

  /           -> page/index.html
  /beat?...   -> heartbeat from the page (every 10 s); logged, 204
  /ev?...     -> one-off event from the page (load, CAF state, errors); logged, 204
  /dummy.png  -> 1x1 PNG used as the keep-alive dummy media item

A watchdog line is logged when no heartbeat has arrived for 30 s, so silence
is visible in the log rather than inferred from a missing line.

Run:  .venv/bin/python server.py      (logs to stdout and server.log)
"""
import base64
import http.server
import pathlib
import threading
import time
import urllib.parse

from common import HERE, Log, load_env

PAGE_DIR = HERE / "page"
log = Log("server.log")
env = load_env()
PORT = int(env["PORT"])

# 1x1 opaque black PNG
DUMMY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)

state = {"last_beat": None, "last_load": None, "silent_logged": 0}
lock = threading.Lock()


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(PAGE_DIR), **kw)

    def log_message(self, fmt, *args):  # replace default stderr logging
        pass

    def _no_content(self):
        self.send_response(204)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        client = self.client_address[0]
        ua = self.headers.get("User-Agent", "")

        if url.path == "/beat":
            with lock:
                prev = state["last_beat"]
                state["last_beat"] = time.time()
                state["silent_logged"] = 0
                gap = f"{state['last_beat'] - prev:.1f}s" if prev else "first"
                if q.get("load") != state["last_load"]:
                    gap += "  NEW-PAGE-LOAD" if state["last_load"] else ""
                    state["last_load"] = q.get("load")
            log(f"BEAT  {client}  gap={gap}  " + "  ".join(f"{k}={v}" for k, v in q.items()))
            return self._no_content()

        if url.path == "/ev":
            log(f"EVENT {client}  " + "  ".join(f"{k}={v}" for k, v in q.items()))
            return self._no_content()

        if url.path == "/dummy.png":
            log(f"GET   {client}  /dummy.png  (keep-alive media fetched)  UA={ua}")
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(DUMMY_PNG)))
            self.end_headers()
            self.wfile.write(DUMMY_PNG)
            return

        log(f"GET   {client}  {self.path}  UA={ua}")
        return super().do_GET()


def watchdog():
    while True:
        time.sleep(5)
        with lock:
            lb = state["last_beat"]
            if lb is None:
                continue
            silent = time.time() - lb
            # log at 30 s, then every 60 s of continued silence
            step = 30 if state["silent_logged"] == 0 else 60
            if silent >= state["silent_logged"] + step:
                state["silent_logged"] = int(silent)
                log(f"SILENT no heartbeat for {int(silent)}s (page frozen, closed or unreachable)")


if __name__ == "__main__":
    threading.Thread(target=watchdog, daemon=True).start()
    srv = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    lan = env.get("LAN_IP", "<lan-ip>")
    log(f"SERVER start on 0.0.0.0:{PORT}  cast URL: http://{lan}:{PORT}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        log("SERVER stop")
