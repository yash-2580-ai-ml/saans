from datetime import datetime, timedelta

from app.models import Band, Station, Window
from app.ranking import copy_band, effective_aqi, flag_band


REASONS: dict[Band, str] = {
    "good": "Long outing is fine.",
    "moderate": "Normal outing; sensitive children may cough.",
    "poor": "Keep it short; keep the mask on.",
    "very_poor": "Quick errand only; mask mandatory.",
    "severe": "Keep the child indoors unless unavoidable.",
}
MASK_FROM: Band = "moderate"
INHALER_FROM: Band = "poor"
CAR_FROM: Band = "very_poor"
_BAND_LEVEL: dict[Band, int] = {
    "good": 0,
    "moderate": 1,
    "poor": 2,
    "very_poor": 3,
    "severe": 4,
}


def _slots(now: datetime) -> list[tuple[datetime, datetime]]:
    first_start: datetime = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    return [
        (first_start + timedelta(hours=2 * index), first_start + timedelta(hours=2 * (index + 1)))
        for index in range(6)
    ]


def build_windows(
    now: datetime, series: list[list[Station]]
) -> tuple[list[Window], list[str]]:
    windows: list[Window] = []
    skipped: list[str] = []

    for start, end in _slots(now):
        stations: list[Station] = series.pop(0)
        if not stations:
            skipped.append(start.strftime("%H:%M"))
            continue

        band: Band = flag_band(stations)
        copy: Band = copy_band(stations)
        peak: Station = max(stations, key=lambda station: station.aqi)
        effective: int = max(
            effective_aqi(station.aqi, station.distance_km) for station in stations
        )
        windows.append(
            Window(
                start=start.strftime("%H:%M"),
                end=end.strftime("%H:%M"),
                band=band,
                effective_aqi=effective,
                reason=(
                    f"Peak {peak.aqi} at {peak.name}, {peak.distance_km:.1f} km out. "
                    + REASONS[copy]
                ),
                mask=_BAND_LEVEL[copy] >= _BAND_LEVEL[MASK_FROM],
                inhaler=_BAND_LEVEL[copy] >= _BAND_LEVEL[INHALER_FROM],
                take_car=_BAND_LEVEL[copy] >= _BAND_LEVEL[CAR_FROM],
            )
        )

    return windows, skipped
