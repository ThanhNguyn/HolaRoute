"""FastAPI routing service wrapping engine.routing (Phase 5)."""

from __future__ import annotations

import logging
import os
import time
import unicodedata
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncIterator, Sequence

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from engine.graph.packaging import LoadedPackage, load_package
from engine.routing import (
    RouteRequest,
    RoutingGraph,
    graph_from_package,
    haversine_m,
    plan_transit_journey,
    route,
)

from .schemas import (
    HealthResponse,
    MetadataResponse,
    ModeCoverage,
    POIItem,
    POISearchResponse,
    ReadyResponse,
    RouteAPIRequest,
    RouteAPIResponse,
    TransitAPIRequest,
    TransitAPIResponse,
)

LOGGER = logging.getLogger("holaroute.api")
DEFAULT_GRAPH_DIR = Path("data/processed/graphs")
DEFAULT_LIMITATIONS = [
    "Toàn bộ 5.394 dòng access hiện ở trạng thái unknown (fail-closed) chờ bằng chứng E2/VNU.",
    "Tốc độ và hệ số theo giờ (F5) là giả định mô hình chưa hiệu chuẩn, không phải traffic realtime.",
    "GTFS World Bank Hà Nội 2018 là dữ liệu lịch sử, không đại diện lịch 2026.",
]


def _normalize_vi(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn").strip()


@dataclass
class APIRuntime:
    ready: bool
    package: LoadedPackage | None = None
    graphs: dict[str, RoutingGraph] | None = None
    pois: tuple[POIItem, ...] = ()
    transit_network: Any = None
    error_reason: str = ""

    @property
    def dataset_id(self) -> str:
        if self.package is None:
            return "unavailable"
        return str(self.package.manifest.get("dataset_id", "hoa-lac"))

    @property
    def snapshot_id(self) -> str:
        if self.package is None:
            return "unavailable"
        return str(self.package.manifest.get("snapshot_id", "unknown"))

    @property
    def graph_version(self) -> str:
        return f"{self.dataset_id}@{self.snapshot_id}"


def _build_runtime(
    graph_dir: Path | None,
    loaded_package: LoadedPackage | None = None,
    routing_graphs: dict[str, RoutingGraph] | None = None,
    pois: Sequence[POIItem] = (),
    transit_network: Any = None,
) -> APIRuntime:
    if routing_graphs is not None:
        return APIRuntime(
            ready=True,
            package=loaded_package,
            graphs=dict(routing_graphs),
            pois=tuple(pois),
            transit_network=transit_network,
        )
    pkg = loaded_package
    if pkg is None:
        target_dir = graph_dir or DEFAULT_GRAPH_DIR
        try:
            pkg = load_package(target_dir)
        except Exception as exc:  # noqa: BLE001 - readiness reports unavailable without crashing app
            LOGGER.warning("graph_load_failed dir=%s error=%s", target_dir, type(exc).__name__)
            return APIRuntime(ready=False, pois=tuple(pois), transit_network=transit_network, error_reason="graph_unavailable")
    graphs = {mode: graph_from_package(pkg, mode) for mode in ("foot", "motorcycle", "motorcar")}
    return APIRuntime(
        ready=True,
        package=pkg,
        graphs=graphs,
        pois=tuple(pois),
        transit_network=transit_network,
    )


def _snap_to_nearest_node(
    graph: RoutingGraph, lon: float, lat: float, max_snap_m: float
) -> tuple[str | None, float | None]:
    if not graph.coords:
        return None, None
    best_node: str | None = None
    best_dist = float("inf")
    for nid, coord in graph.coords.items():
        if nid not in graph.outgoing:
            continue
        d = haversine_m((lon, lat), coord)
        if d < best_dist:
            best_dist = d
            best_node = nid
    if best_node is None or best_dist > max_snap_m:
        return None, (best_dist if best_node is not None else None)
    return best_node, best_dist


def create_app(
    *,
    graph_dir: Path | None = None,
    loaded_package: LoadedPackage | None = None,
    routing_graphs: dict[str, RoutingGraph] | None = None,
    pois: Sequence[POIItem] = (),
    transit_network: Any = None,
) -> FastAPI:
    """Create configured FastAPI app; loads graph artifacts once during lifespan."""

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        env_dir = os.environ.get("HOLAROUTE_GRAPH_DIR")
        resolved_dir = graph_dir or (Path(env_dir) if env_dir else DEFAULT_GRAPH_DIR)
        application.state.runtime = _build_runtime(
            resolved_dir,
            loaded_package=loaded_package,
            routing_graphs=routing_graphs,
            pois=pois,
            transit_network=transit_network,
        )
        yield

    application = FastAPI(
        title="HolaRoute Routing API",
        version="0.1.0",
        description="REST API định tuyến đa phương tiện cho khu đô thị ĐHQGHN tại Hòa Lạc.",
        lifespan=lifespan,
    )

    @application.middleware("http")
    async def request_id_and_log(request: Request, call_next: Any) -> Any:
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.state.request_id = req_id
        t0 = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        response.headers["X-Request-ID"] = req_id
        LOGGER.info(
            "api_request id=%s method=%s path=%s status=%s elapsed_ms=%s",
            req_id,
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        req_id = getattr(request.state, "request_id", uuid.uuid4().hex)
        LOGGER.error("api_unhandled_error id=%s type=%s", req_id, type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"request_id": req_id, "status": "internal_error", "message": "internal server error"},
        )

    def _runtime(request: Request) -> APIRuntime:
        rt: APIRuntime | None = getattr(request.app.state, "runtime", None)
        if rt is None:
            raise HTTPException(status_code=503, detail="graph_unavailable")
        return rt

    @application.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse()

    @application.get("/ready", response_model=ReadyResponse)
    def ready(request: Request) -> Any:
        rt = _runtime(request)
        if not rt.ready:
            return JSONResponse(
                status_code=503,
                content=ReadyResponse(ready=False, reason=rt.error_reason or "graph_unavailable").model_dump(),
            )
        return ReadyResponse(ready=True, graph_version=rt.graph_version, snapshot_id=rt.snapshot_id)

    @application.get("/metadata", response_model=MetadataResponse)
    def metadata(request: Request) -> MetadataResponse:
        rt = _runtime(request)
        if not rt.ready or rt.graphs is None:
            raise HTTPException(status_code=503, detail="graph_unavailable")
        modes: list[ModeCoverage] = []
        for mode in ("foot", "motorcycle", "motorcar"):
            g = rt.graphs.get(mode)
            allowed = len(g.edges) if g is not None else 0
            modes.append(
                ModeCoverage(
                    mode=mode,
                    allowed_edges=allowed,
                    routable=allowed > 0,
                    status="ready" if allowed > 0 else "no_allowed_edges",
                )
            )
        schema_ver = str(rt.package.manifest.get("schema_version", "phase3-graph-package-1")) if rt.package else "phase4-routing-1"
        return MetadataResponse(
            dataset_id=rt.dataset_id,
            snapshot_id=rt.snapshot_id,
            schema_version=schema_ver,
            coverage="VNU-HNU Hoa Lac campus (provisional buffer candidate)",
            modes=modes,
            pois_count=len(rt.pois),
            limitations=DEFAULT_LIMITATIONS,
        )

    @application.get("/pois/search", response_model=POISearchResponse)
    def search_pois(
        request: Request,
        q: str = Query(default="", max_length=100),
        category: str | None = Query(default=None, max_length=64),
        limit: int = Query(default=20, ge=1, le=50),
        offset: int = Query(default=0, ge=0),
    ) -> POISearchResponse:
        rt = _runtime(request)
        norm_q = _normalize_vi(q)
        norm_cat = _normalize_vi(category) if category else None
        matched = [
            item
            for item in rt.pois
            if (not norm_q or norm_q in _normalize_vi(item.name))
            and (not norm_cat or norm_cat == _normalize_vi(item.category))
        ]
        page = matched[offset : offset + limit]
        return POISearchResponse(query=q, total=len(matched), offset=offset, limit=limit, items=page)

    @application.post("/route", response_model=RouteAPIResponse)
    def compute_route(request: Request, body: RouteAPIRequest) -> Any:
        t0 = time.perf_counter()
        rt = _runtime(request)
        req_id = getattr(request.state, "request_id", uuid.uuid4().hex)
        if not rt.ready or rt.graphs is None:
            return JSONResponse(
                status_code=503,
                content={"request_id": req_id, "status": "graph_unavailable", "reason": "graph_unavailable"},
            )
        graph = rt.graphs.get(body.mode)
        if graph is None or not graph.edges:
            elapsed = round((time.perf_counter() - t0) * 1000.0, 3)
            return RouteAPIResponse(
                request_id=req_id,
                status="no_allowed_edges",
                reason="EVIDENCE_UNVERIFIED",
                message="Profile hiện có 0 cạnh allowed (fail-closed do access_status=unknown).",
                algorithm=body.algorithm,
                graph_version=rt.graph_version,
                snapshot_id=rt.snapshot_id,
                schema_version="phase4-routing-1",
                routes=[],
                search_stats={},
                warnings=["Graph sản phẩm Hòa Lạc chưa có bằng chứng E2/VNU xác minh quyền lưu thông."],
                assumptions=DEFAULT_LIMITATIONS,
                timing_ms={"total_ms": elapsed, "snap_ms": 0.0, "engine_ms": 0.0},
            )

        t_snap = time.perf_counter()
        src_node, _src_d = _snap_to_nearest_node(graph, body.origin.lon, body.origin.lat, body.max_snap_m)
        dst_node, _dst_d = _snap_to_nearest_node(graph, body.destination.lon, body.destination.lat, body.max_snap_m)
        snap_ms = round((time.perf_counter() - t_snap) * 1000.0, 3)
        if src_node is None or dst_node is None:
            elapsed = round((time.perf_counter() - t0) * 1000.0, 3)
            return RouteAPIResponse(
                request_id=req_id,
                status="snap_failed",
                reason="no_nearby_allowed_node",
                message="Không tìm thấy node hợp lệ trong phạm vi max_snap_m.",
                algorithm=body.algorithm,
                graph_version=rt.graph_version,
                snapshot_id=rt.snapshot_id,
                schema_version="phase4-routing-1",
                routes=[],
                search_stats={},
                warnings=[],
                assumptions=DEFAULT_LIMITATIONS,
                timing_ms={"total_ms": elapsed, "snap_ms": snap_ms, "engine_ms": 0.0},
            )

        opts: dict[str, Any] = {}
        if body.max_overlap is not None:
            opts["max_overlap"] = body.max_overlap
        if body.avoid_area is not None:
            opts["avoid_area"] = body.avoid_area.model_dump()

        t_eng = time.perf_counter()
        result = route(
            graph,
            RouteRequest(
                source=src_node,
                target=dst_node,
                mode=body.mode,
                objective=body.objective,
                departure_time=body.departure_time,
                k=body.k,
                options=opts,
            ),
            algorithm=body.algorithm,
        )
        engine_ms = round((time.perf_counter() - t_eng) * 1000.0, 3)
        payload = result.to_dict()
        elapsed = round((time.perf_counter() - t0) * 1000.0, 3)
        return RouteAPIResponse(
            request_id=req_id,
            status=payload["status"],
            reason=payload["reason"],
            message=payload["message"],
            algorithm=payload["algorithm"],
            graph_version=payload["graph_version"],
            snapshot_id=payload["snapshot_id"],
            schema_version=payload["schema_version"],
            routes=payload["routes"],
            search_stats=payload["search_stats"],
            warnings=payload["warnings"],
            assumptions=DEFAULT_LIMITATIONS,
            timing_ms={"total_ms": elapsed, "snap_ms": snap_ms, "engine_ms": engine_ms},
        )

    @application.post("/transit", response_model=TransitAPIResponse)
    def compute_transit(request: Request, body: TransitAPIRequest) -> TransitAPIResponse:
        rt = _runtime(request)
        req_id = getattr(request.state, "request_id", uuid.uuid4().hex)
        if rt.transit_network is None:
            return TransitAPIResponse(
                request_id=req_id,
                status="no_service",
                reason="gtfs_not_loaded",
                found=False,
                journey=None,
                warnings=["GTFS World Bank Hà Nội 2018 chưa được nạp vào runtime."],
            )
        journey = plan_transit_journey(
            rt.transit_network,
            source=body.source,
            target=body.target,
            departure_time=body.departure_time,
            service_date=body.service_date,
        )
        return TransitAPIResponse(
            request_id=req_id,
            status="ok" if journey.found else "no_route",
            reason="" if journey.found else "unreachable",
            found=journey.found,
            journey=journey.to_dict(),
            warnings=["GTFS World Bank Hà Nội 2018 là dữ liệu lịch sử, không phải lịch 2026."],
        )

    return application


app = create_app()
