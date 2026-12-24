"""Pydantic v2 request/response schemas for HolaRoute API (Phase 5)."""

from __future__ import annotations

import math
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

RoadMode = Literal["foot", "motorcycle", "motorcar"]
Objective = Literal["shortest", "fastest"]
AlgorithmName = Literal["dijkstra", "astar", "bidirectional", "alt", "ch", "yen", "time_dependent"]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ReadyResponse(BaseModel):
    ready: bool
    graph_version: str | None = None
    snapshot_id: str | None = None
    reason: str = ""


class ModeCoverage(BaseModel):
    mode: RoadMode
    allowed_edges: int
    routable: bool
    status: str


class MetadataResponse(BaseModel):
    dataset_id: str
    snapshot_id: str
    schema_version: str
    coverage: str
    modes: list[ModeCoverage]
    pois_count: int
    limitations: list[str]


class POIItem(BaseModel):
    id: str
    name: str
    category: str
    lon: float
    lat: float
    source: str
    evidence_status: str


class POISearchResponse(BaseModel):
    query: str
    total: int
    offset: int
    limit: int
    items: list[POIItem]


class Coord(BaseModel):
    lon: float = Field(..., ge=-180.0, le=180.0, description="WGS84 longitude")
    lat: float = Field(..., ge=-90.0, le=90.0, description="WGS84 latitude")

    @field_validator("lon", "lat")
    @classmethod
    def check_finite(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("coordinate must be finite")
        return value


class AvoidArea(BaseModel):
    type: Literal["Polygon"]
    coordinates: list[list[list[float]]]


class RouteAPIRequest(BaseModel):
    origin: Coord
    destination: Coord
    mode: RoadMode = "foot"
    objective: Objective = "shortest"
    algorithm: AlgorithmName = "dijkstra"
    departure_time: str | None = Field(default=None, max_length=64)
    k: int = Field(default=1, ge=1, le=10)
    max_overlap: float | None = Field(default=None, ge=0.0, le=1.0)
    avoid_area: AvoidArea | None = None
    max_snap_m: float = Field(default=100.0, gt=0.0, le=500.0)


class SearchTraceVertex(BaseModel):
    node_id: str
    phase: str = "forward"
    order: int = 0
    lon: float | None = None
    lat: float | None = None


class SearchTraceResponse(BaseModel):
    algorithm: str
    objective: str = ""
    expanded: list[SearchTraceVertex] = Field(default_factory=list)
    settled: list[SearchTraceVertex] = Field(default_factory=list)


class RouteAPIResponse(BaseModel):
    request_id: str
    status: str
    reason: str
    message: str
    algorithm: str
    graph_version: str
    snapshot_id: str
    schema_version: str
    routes: list[dict[str, Any]]
    search_stats: dict[str, Any]
    search_trace: SearchTraceResponse | None = None
    warnings: list[str]
    assumptions: list[str]
    timing_ms: dict[str, float]


class TransitAPIRequest(BaseModel):
    source: str = Field(..., min_length=1, max_length=128)
    target: str = Field(..., min_length=1, max_length=128)
    departure_time: str = Field(..., min_length=1, max_length=64)
    service_date: str = Field(default="", max_length=32)


class TransitAPIResponse(BaseModel):
    request_id: str
    status: str
    reason: str
    found: bool
    journey: dict[str, Any] | None = None
    warnings: list[str] = Field(default_factory=list)
