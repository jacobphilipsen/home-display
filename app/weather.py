"""Current weather from Open-Meteo (no key), cached 15 min. None on failure."""
from __future__ import annotations

import json
import threading
import time
import urllib.parse
import urllib.request

_cache = {"at": 0.0, "data": None}
_lock = threading.Lock()
TTL = 15 * 60


def _kind(code: int) -> str:
    if code in (0, 1):
        return "clear"
    if code in (2,):
        return "partly"
    if code in (3, 45, 48):
        return "cloud"
    if code >= 95:
        return "storm"
    return "rain"


def get(lat: str, lon: str, tz: str):
    with _lock:
        if time.time() - _cache["at"] < TTL:
            return _cache["data"]
        q = urllib.parse.urlencode({
            "latitude": lat, "longitude": lon, "timezone": tz, "forecast_days": 5,
            "current": "temperature_2m,weather_code,is_day",
            "daily": "temperature_2m_max,temperature_2m_min,weather_code",
        })
        try:
            with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{q}", timeout=10) as r:
                j = json.load(r)
            c, dly = j["current"], j["daily"]
            data = {"now": round(c["temperature_2m"]), "hi": round(dly["temperature_2m_max"][0]),
                    "lo": round(dly["temperature_2m_min"][0]), "kind": _kind(int(c["weather_code"])),
                    "is_day": bool(c.get("is_day", 1)),
                    "days": [{"date": d, "hi": round(hi), "lo": round(lo), "kind": _kind(int(code))}
                             for d, hi, lo, code in zip(dly["time"], dly["temperature_2m_max"],
                                                        dly["temperature_2m_min"], dly["weather_code"])]}
        except Exception as e:
            print(f"weather fetch failed: {e}", flush=True)
            data = _cache["data"]  # keep last good value
        _cache.update(at=time.time(), data=data)
        return data
