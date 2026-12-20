from typing import Literal

from pydantic import BaseModel, Field


Band = Literal["good", "moderate", "poor", "very_poor", "severe", "hazardous"]

class Locality(BaseModel):
    id: str
    name: str
    lat: float
    lon: float


class WindowRequest(BaseModel):
    locality_id: str
    child_age: int = Field(ge=0, le=18)
    # Bound to HH:MM format.
    planned_time: str = Field(pattern=r"^\d{2}:\d{2}$")


class Station(BaseModel):
    id: int
    name: str
    distance_km: float
    age_minutes: int
    aqi: int

    @property
    def stale(self) -> bool:
        return self.age_minutes > 90


class Window(BaseModel):
    start: str
    end: str
    band: Band
    effective_aqi: int
    reason: str
    mask: bool
    inhaler: bool
    take_car: bool


class WindowResponse(BaseModel):
    locality: Locality
    coverage: Literal["full", "partial"]
    nearest_km: float
    newest_minutes: int
    windows: list[Window]


class Health(BaseModel):
    ok: bool
    stations_seeded: int
