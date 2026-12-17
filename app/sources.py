import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

from app.models import Locality, Station
from app.ranking import haversine_km

load_dotenv()
SEED = Path("app/seed")
RADIUS_KM = 8.0


def _load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def _fetch() -> list[dict]:
    base = os.environ["OPENAQ_BASE"]
    if base.startswith("file://"):
        return _load(Path(base.removeprefix("file://")))
    resp = httpx.get(base, timeout=8.0)
    resp.raise_for_status()
    rows = resp.json()
    return rows["results"] if isinstance(rows, dict) else rows


def localities() -> list[Locality]:
    return [Locality(**row) for row in _load(SEED / "localities.json")]


def find(locality_id: str) -> Locality:
    for loc in localities():
        if loc.id == locality_id:
            return loc
    raise KeyError(locality_id)


def stations_near(loc: Locality, radius_km: float = RADIUS_KM, limit: int = 40) -> list[Station]:
    rows = _fetch()
    if not rows:
        raise RuntimeError("station source returned no usable rows")
    scored = []
    for row in rows:
        point = Locality(id=str(row["id"]), name=row["name"], lat=row["lat"], lon=row["lon"])
        km = haversine_km(loc, point)
        if km > radius_km:
            continue
        scored.append(
            Station(
                id=row["id"],
                name=row["name"],
                distance_km=round(km, 2),
                age_minutes=row["age_minutes"],
                aqi=row["aqi"],
            )
        )
    scored.sort(key=lambda s: s.distance_km)
    return scored[:limit]