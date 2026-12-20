import os
import time
from datetime import datetime

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware

from app import cache, sources
from app.models import Health, Locality, Station, WindowRequest, WindowResponse
from app.windows import build_windows

load_dotenv()
app = FastAPI(title="saans")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Saans-Ms", "X-Saans-Cache", "X-Saans-Source", "X-Saans-Dropped"],
)

# no hourly forecast feed, so each 2-hour slot is today's reading shaped by a typical Delhi day
DIURNAL = [1.05, 0.96, 0.88, 0.90, 1.02, 1.12]


def _shaped(stations, factor):
    return [s.model_copy(update={"aqi": max(1, int(s.aqi * factor))}) for s in stations]


def _locality(locality_id: str) -> Locality:
    try:
        return sources.find(locality_id)
    except KeyError:
        raise HTTPException(404, "unknown locality")


@app.get("/health", response_model=Health)
def health():
    return Health(ok=True, stations_seeded=len(sources._load(sources.SEED / "stations.json")))


@app.get("/localities", response_model=list[Locality])
def localities():
    return sources.localities()


@app.get("/stations/{locality_id}", response_model=list[Station])
def stations(locality_id: str):
    return sources.stations_near(_locality(locality_id))


@app.post("/windows", response_model=WindowResponse)
def windows(req: WindowRequest, response: Response):
    started = time.perf_counter()
    loc = _locality(req.locality_id)
    source = "openaq-api" if os.environ["OPENAQ_BASE"].startswith("http") else "local-file"
    response.headers["X-Saans-Source"] = source

    k = cache.key(req.locality_id, req.child_age, req.planned_time)
    cached = cache.get(k)
    if cached:
        response.headers["X-Saans-Cache"] = "hit"
        response.headers["X-Saans-Ms"] = str(int((time.perf_counter() - started) * 1000))
        response.headers["X-Saans-Dropped"] = str(cached.get("dropped", 0))
        return WindowResponse(**cached)

    response.headers["X-Saans-Cache"] = "miss"
    rows = sources.stations_near(loc)
    dropped = sum(1 for s in rows if s.stale)
    found, skipped = build_windows(req.planned_time, datetime.now(), [_shaped(rows, f) for f in DIURNAL])
    if not found:
        raise HTTPException(503, "no usable readings right now")

    fresh = [s for s in rows if not s.stale]
    body = WindowResponse(
        locality=loc,
        coverage="partial" if skipped else "full",
        nearest_km=fresh[0].distance_km if fresh else 0.0,
        newest_minutes=min((s.age_minutes for s in fresh), default=0),
        windows=found[:3],
    )
    cache.put(k, body.model_dump() | {"dropped": dropped})
    response.headers["X-Saans-Ms"] = str(int((time.perf_counter() - started) * 1000))
    response.headers["X-Saans-Dropped"] = str(dropped)
    return body



from mangum import Mangum

handler = Mangum(app)

from fastapi.staticfiles import StaticFiles

app.mount("/", StaticFiles(directory="web", html=True), name="web")