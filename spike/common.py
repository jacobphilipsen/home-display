"""Shared helpers for the spike scripts: .env loading and timestamped logging."""
import datetime as dt
import os
import pathlib

HERE = pathlib.Path(__file__).resolve().parent


def load_env():
    env = {}
    path = HERE / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    env.update({k: v for k, v in os.environ.items() if k in ("HUB_HOST", "LAN_IP", "PORT")})
    env.setdefault("PORT", "8780")
    return env


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


class Log:
    """Print and append to a log file in spike/ (*.log is gitignored)."""

    def __init__(self, name):
        self.path = HERE / name

    def __call__(self, msg):
        line = f"{now()}  {msg}"
        print(line, flush=True)
        with self.path.open("a") as f:
            f.write(line + "\n")
