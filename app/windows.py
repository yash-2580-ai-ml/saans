from datetime import datetime, timedelta

from app.models import Station, Window
from app.ranking import copy_band, flag_band

REASONS = {
    "good": "Air is clean right now — a long outing is fine.",
    "moderate": "Acceptable for a normal outing; sensitive children may cough.",
    "poor": "Keep it short and keep the mask on.",
    "very_poor": "Restrict to a quick errand, mask mandatory.",
    "severe": "Keep the child indoors unless unavoidable.",
    "hazardous": "Stay indoors; even a short walk is a health risk today.",
}
RANK = {"good": 0, "moderate": 1, "poor": 2, "very_poor": 3, "severe": 4, "hazardous": 5}
MASK_FROM = 1
INHALER_FROM = 2
CAR_FROM = 3


def anchor(now: datetime, planned_time: str) -> datetime:
    hour, minute = (int(part) for part in planned_time.split(":"))
    start = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return start if start > now else start + timedelta(days=1)


def _slots(start_at: datetime) -> list[tuple[datetime, datetime]]:
    return [(start_at + timedelta(hours=2 * i), start_at + timedelta(hours=2 * i + 2)) for i in range(6)]


def span(station: Station) -> str:
    metres = int(station.distance_km * 1000)
    return f"{metres} m" if metres < 1000 else f"{station.distance_km:.1f} km"


def build_windows(planned_time: str, now: datetime, series: list[list]) -> tuple[list[Window], list[str]]:
    out, skipped = [], []
    for start, end in _slots(anchor(now, planned_time)):
        stations = series.pop(0) if series else []
        if not stations:
            skipped.append(start.strftime("%H:%M"))
            continue
        fresh = [s for s in stations if not s.stale] or stations
        flag = flag_band(stations)
        copy = copy_band(stations)
        peak = max(fresh, key=lambda s: s.aqi)
        degree = RANK.get(flag, 2)
        out.append(
            Window(
                start=start.strftime("%H:%M"),
                end=end.strftime("%H:%M"),
                band=flag,
                effective_aqi=peak.aqi,
                reason=f"Peak {peak.aqi} at {peak.name}, {span(peak)} away. {REASONS[copy]}",
                mask=degree >= MASK_FROM,
                inhaler=degree >= INHALER_FROM,
                take_car=degree >= CAR_FROM,
            )
        )
    return out, skipped