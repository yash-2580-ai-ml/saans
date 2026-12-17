import json
import math
import os
import pathlib

import httpx

from app.models import Locality, Station
from app.ranking import haversine_km


_SEED_DIR: pathlib.Path = pathlib.Path(__file__).parent / "seed"


def _read_json_source() -> list[object]:
    source: str = os.environ["OPENAQ_BASE"]
    if source.startswith("file://"):
        source_path: str = source[len("file://") :]
        if source_path.startswith("/") and len(source_path) > 2 and source_path[2] == ":":
            source_path = source_path[1:]
        with pathlib.Path(source_path).open(encoding="utf-8") as source_file:
            rows: object = json.load(source_file)
    else:
        response: httpx.Response = httpx.get(source, timeout=10.0)
        response.raise_for_status()
        rows = response.json()

    if not isinstance(rows, list):
        raise ValueError("station source must return a JSON list")
    if not rows:
        raise RuntimeError("station source returned no usable rows")
    return rows


def localities() -> list[Locality]:
    source_path: pathlib.Path = _SEED_DIR / "localities.json"
    if not source_path.exists():
        source_path = _SEED_DIR / "stations.json"

    with source_path.open(encoding="utf-8") as source_file:
        rows: object = json.load(source_file)
    if not isinstance(rows, list):
        raise ValueError("locality seed must be a JSON list")

    return [
        Locality(
            id=str(row["id"]),
            name=str(row["name"]),
            lat=float(row["lat"]),
            lon=float(row["lon"]),
        )
        for row in rows
        if isinstance(row, dict)
    ]


def stations_near(
    loc: Locality, radius_km: float = 8.0, limit: int = 40
) -> list[Station]:
    rows: list[object] = _read_json_source()
    stations_with_distance: list[tuple[Station, float]] = []

    for row in rows:
        if not isinstance(row, dict):
            continue
        station_locality: Locality = Locality(
            id=str(row["id"]),
            name=str(row["name"]),
            lat=float(row["lat"]),
            lon=float(row["lon"]),
        )
        distance_km: float = haversine_km(loc, station_locality)
        if math.isfinite(distance_km) and distance_km <= radius_km:
            station: Station = Station(
                id=int(row["id"]),
                name=str(row["name"]),
                distance_km=distance_km,
                age_minutes=int(row["age_minutes"]),
                aqi=int(row["aqi"]),
            )
            stations_with_distance.append((station, distance_km))

    stations_with_distance.sort(key=lambda station_and_distance: station_and_distance[1])
    return [station for station, _ in stations_with_distance[:limit]]
