from datetime import datetime, timedelta

from app.models import Window
from app.ranking import Band, copy_band, flag_band

REASONS = {
    "good": "Air is clean right now — a long outing is fine.",
    "moderate": "Acceptable for a normal outing; sensitive children may cough.",
    "poor": "Keep it short and keep the mask on.",
    "very_poor": "Restrict to a quick errand, mask mandatory.",
    "severe": "Keep the child indoors unless unavoidable.",
}
RANK = {"good": 0, "moderate": 1, "poor": 2, "very_poor": 3, "severe": 4}
MASK_FROM = 1
INHALER_FROM = 2
CAR_FROM = 3


def _slots(now: datetime) -> list[tuple[datetime, datetime]]:
    base = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    return [(base + timedelta(hours=2 * i), base + timedelta(hours=2 * i + 2)) for i in range(6)]


def build_windows(now: datetime, series: list[list]) -> tuple[list[Window], list[str]]:
    out, skipped = [], []
    for start, end in _slots(now):
        stations = series.pop(0) if series else []
        if not stations:
            skipped.append(start.strftime("%H:%M"))
            continue
        fresh = [s for s in stations if not s.stale] or stations
        flag = flag_band(stations)
        copy = copy_band(stations)
        peak = max(fresh, key=lambda s: s.aqi)
        degree = RANK[flag]
        out.append(
            Window(
                start=start.strftime("%H:%M"),
                end=end.strftime("%H:%M"),
                band=flag,
                effective_aqi=peak.aqi,
                reason=f"Peak {peak.aqi} at {peak.name}, {peak.distance_km:.1f} km out. {REASONS[copy]}",
                mask=degree >= MASK_FROM,
                inhaler=degree >= INHALER_FROM,
                take_car=degree >= CAR_FROM,
            )
        )
    return out, skipped