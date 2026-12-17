from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app import cache, sources
from app.models import Health, Locality, WindowRequest, WindowResponse
from app.windows import build_windows

app = FastAPI(title="saans")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health", response_model=Health)
def health():
    return Health(ok=True, stations_seeded=len(sources._load(sources.SEED / "stations.json")))


@app.get("/localities", response_model=list[Locality])
def localities():
    return sources.localities()


@app.post("/windows", response_model=WindowResponse)
def windows(req: WindowRequest):
    try:
        loc = sources.find(req.locality_id)
    except KeyError:
        raise HTTPException(404, "unknown locality")

    k = cache.key(req.locality_id, req.child_age, req.planned_time)
    cached = cache.get(k)
    if cached:
        return WindowResponse(**cached)

    now = datetime.now()
    slots = build_windows(now, [sources.stations_near(loc) for _ in range(6)])
    found, skipped = slots

    if not found:
        raise HTTPException(503, "no usable readings right now")

    fresh = [s for s in sources.stations_near(loc) if not s.stale]
    body = WindowResponse(
        locality=loc,
        coverage="partial" if skipped else "full",
        nearest_km=fresh[0].distance_km if fresh else 0.0,
        newest_minutes=min((s.age_minutes for s in fresh), default=0),
        windows=found[:3],
    )
    cache.put(k, body.model_dump())
    return body
