from math import asin, cos, radians, sin, sqrt

from app.models import Band, Locality, Station


SVG_IS_THE_LINE: float = 0.5


def haversine_km(a: Locality, b: Locality) -> float:
    latitude_delta: float = radians(b.lat - a.lat)
    longitude_delta: float = radians(b.lon - a.lon)
    latitude_a: float = radians(a.lat)
    latitude_b: float = radians(b.lat)
    haversine: float = (
        sin(latitude_delta / 2) ** 2
        + cos(latitude_a) * cos(latitude_b) * sin(longitude_delta / 2) ** 2
    )
    return 2 * 6371 * asin(sqrt(haversine))


# Near stations drive the flag; far ones still count but degrade 15 AQI per km past half a kilometre.
def effective_aqi(reading: int, distance_km: float) -> int:
    return int(max(reading, 1 + 15 * max(distance_km - SVG_IS_THE_LINE, 0)))

def band_of(aqi: int) -> Band:
    if aqi <= 50:
        return "good"
    if aqi <= 100:
        return "moderate"
    if aqi <= 200:
        return "poor"
    if aqi <= 300:
        return "very_poor"
    if aqi <= 400:
        return "severe"
    return "hazardous"

def flag_band(stations: list[Station]) -> Band:
    current_stations: list[Station] = [station for station in stations if not station.stale]
    if not current_stations:
        return "severe"
    nearest: Station = min(current_stations, key=lambda station: station.distance_km)
    return band_of(effective_aqi(nearest.aqi, nearest.distance_km))


def copy_band(stations: list[Station]) -> Band:
    current_stations: list[Station] = [station for station in stations if not station.stale]
    if not current_stations:
        return "severe"
    highest: Station = max(
        current_stations,
        key=lambda station: effective_aqi(station.aqi, station.distance_km),
    )
    return band_of(effective_aqi(highest.aqi, highest.distance_km))
