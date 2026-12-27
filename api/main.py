"""FastAPI routing service wrapping engine.routing (Phase 5)."""

from __future__ import annotations

import json
import logging
import os
import tempfile
import time
import unicodedata
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncIterator, Sequence

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from engine.graph.packaging import LoadedPackage, load_package
from engine.routing import (
    RouteRequest,
    RoutingGraph,
    build_alt_index,
    build_ch_index,
    graph_from_package,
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
    SearchTraceResponse,
    SearchTraceVertex,
    TransitAPIRequest,
    TransitAPIResponse,
)
from .snapping import snap_point_to_graph

LOGGER = logging.getLogger("holaroute.api")
DEFAULT_GRAPH_DIR = Path("data/processed/graphs")
DEFAULT_POIS_FILE = Path("data/derived/pois-catalogue.json")
DEFAULT_OSM_ENRICHMENT_FILE = Path("data/derived/osm-hoa-lac-enrichment.geojson")
GTFS_ENV_VAR = "HOLAROUTE_GTFS_DIR"
OSM_ENRICHMENT_ENV_VAR = "HOLAROUTE_INCLUDE_OSM_ENRICHMENT"
ACCESS_PROFILE_ENV_VAR = "HOLAROUTE_ACCESS_PROFILE"
CORS_ENV_VAR = "HOLAROUTE_CORS_ORIGINS"
DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)
DEFAULT_LIMITATIONS = [
    "Toàn bộ 5.394 dòng access hiện ở trạng thái unknown (fail-closed) chờ bằng chứng E2/VNU.",
    "Tốc độ và hệ số theo giờ (F5) là giả định mô hình chưa hiệu chuẩn, không phải traffic realtime.",
    "GTFS World Bank Hà Nội 2018 là dữ liệu lịch sử, không đại diện lịch 2026.",
]


def _normalize_vi(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn").strip()


def _resolve_cors_origins(cors_origins: Sequence[str] | None) -> list[str]:
    """Resolve explicit CORS allowlist; never allow wildcard origins."""
    if cors_origins is not None:
        raw = [str(origin).strip() for origin in cors_origins]
    else:
        env_value = os.environ.get(CORS_ENV_VAR, "").strip()
        raw = [item.strip() for item in env_value.split(",")] if env_value else list(DEFAULT_CORS_ORIGINS)
    origins = [origin for origin in raw if origin]
    if "*" in origins:
        raise ValueError(f"{CORS_ENV_VAR} must list explicit origins, not '*'")
    return origins


def _enrich_search_trace(trace: dict[str, Any] | None, graph: RoutingGraph | None) -> SearchTraceResponse | None:
    """Attach graph coordinates to engine F4 events; missing coords stay null."""
    if trace is None:
        return None
    coords = graph.coords if graph is not None else {}

    def _events(key: str) -> list[SearchTraceVertex]:
        enriched: list[SearchTraceVertex] = []
        for order, event in enumerate(trace.get(key) or ()):
            node_id = str(event.get("node_id", ""))
            coord = coords.get(node_id)
            enriched.append(
                SearchTraceVertex(
                    node_id=node_id,
                    phase=str(event.get("phase", "forward")),
                    order=order,
                    lon=coord[0] if coord is not None else None,
                    lat=coord[1] if coord is not None else None,
                )
            )
        return enriched

    return SearchTraceResponse(
        algorithm=str(trace.get("algorithm", "")),
        objective=str(trace.get("objective", "")),
        expanded=_events("expanded"),
        settled=_events("settled"),
    )


@dataclass
class APIRuntime:
    ready: bool
    package: LoadedPackage | None = None
    graphs: dict[str, RoutingGraph] | None = None
    pois: tuple[POIItem, ...] = ()
    transit_network: Any = None
    transfer_model: Any = None
    access_profile: str = "fail_closed"
    error_reason: str = ""
    alt_cache: dict[tuple[str, str], Any] | None = None
    ch_cache: dict[tuple[str, str], Any] | None = None

    def get_alt_index(self, mode: str, objective: str, graph: RoutingGraph) -> Any:
        if self.alt_cache is None:
            self.alt_cache = {}
        key = (mode, objective)
        idx = self.alt_cache.get(key)
        if idx is None or getattr(idx, "graph_version", None) != graph.graph_version:
            idx = build_alt_index(graph, objective)
            self.alt_cache[key] = idx
        return idx

    def get_ch_index(self, mode: str, objective: str, graph: RoutingGraph) -> Any:
        if self.ch_cache is None:
            self.ch_cache = {}
        key = (mode, objective)
        idx = self.ch_cache.get(key)
        if idx is None or getattr(idx, "graph_version", None) != graph.graph_version:
            idx = build_ch_index(graph, objective)
            self.ch_cache[key] = idx
        return idx

    @property
    def dataset_id(self) -> str:
        if self.access_profile == "osm_heuristic_demo":
            return "hoa-lac-demo"
        if self.package is None:
            return "unavailable"
        return str(self.package.manifest.get("dataset_id", "hoa-lac"))

    @property
    def snapshot_id(self) -> str:
        if self.access_profile == "osm_heuristic_demo":
            return "osm-heuristic-2026-12-14"
        if self.package is None:
            return "unavailable"
        return str(self.package.manifest.get("snapshot_id", "unknown"))

    @property
    def graph_version(self) -> str:
        return f"{self.dataset_id}@{self.snapshot_id}"


def load_osm_enrichment_pois(path: Path = DEFAULT_OSM_ENRICHMENT_FILE) -> tuple[POIItem, ...]:
    """Load named OSM (ODbL 1.0) POIs and bus stops as clearly tagged supplements."""
    if not path.is_file():
        return ()
    raw = json.loads(path.read_text(encoding="utf-8"))
    items: list[POIItem] = []
    for feat in raw.get("features", ()):
        props = feat.get("properties") or {}
        name = str(props.get("name") or "").strip()
        coords = (feat.get("geometry") or {}).get("coordinates") or []
        if not name or len(coords) < 2:
            continue
        kind = str(props.get("kind") or "osm_poi")
        category = "Điểm dừng xe buýt (OSM)" if kind == "bus_stop" else f"OSM ({kind})"
        items.append(
            POIItem(
                id=f"osm:{props.get('osm_id', feat.get('id', ''))}",
                name=name,
                category=category,
                lon=float(coords[0]),
                lat=float(coords[1]),
                source="OpenStreetMap (ODbL 1.0)",
                evidence_status="osm_only",
            )
        )
    return tuple(items)


def load_default_pois(path: Path = DEFAULT_POIS_FILE) -> tuple[POIItem, ...]:
    if not path.is_file():
        return ()
    raw = json.loads(path.read_text(encoding="utf-8"))
    base = tuple(POIItem(**item) for item in raw.get("items", ()))
    if os.environ.get(OSM_ENRICHMENT_ENV_VAR, "").strip() in ("1", "true", "yes"):
        return base + load_osm_enrichment_pois()
    return base


def load_transit_network(gtfs_dir: Path | None) -> Any:
    """Optionally load a raw or already-normalized GTFS feed into a TransitNetwork (F7/CSA)."""
    if gtfs_dir is None or not gtfs_dir.exists():
        return None
    from engine.formats.gtfs import normalize_gtfs
    from engine.graph.transit.model import build_transit_network, load_normalized_gtfs

    try:
        tables = load_normalized_gtfs(gtfs_dir)
    except ValueError:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            normalize_gtfs(gtfs_dir, tmp_path)
            tables = load_normalized_gtfs(tmp_path)
    return build_transit_network(tables, feed_id=gtfs_dir.name)


def _build_runtime(
    graph_dir: Path | None,
    loaded_package: LoadedPackage | None = None,
    routing_graphs: dict[str, RoutingGraph] | None = None,
    pois: Sequence[POIItem] | None = None,
    transit_network: Any = None,
) -> APIRuntime:
    resolved_pois = tuple(pois) if pois is not None else load_default_pois()
    resolved_transit = transit_network
    if resolved_transit is None:
        env_gtfs = os.environ.get(GTFS_ENV_VAR, "").strip()
        if env_gtfs:
            try:
                resolved_transit = load_transit_network(Path(env_gtfs))
            except Exception as exc:  # noqa: BLE001 - API degrades to no_service if GTFS fails
                LOGGER.warning("gtfs_load_failed dir=%s error=%s", env_gtfs, type(exc).__name__)
    if routing_graphs is not None:
        return APIRuntime(
            ready=True,
            package=loaded_package,
            graphs=dict(routing_graphs),
            pois=resolved_pois,
            transit_network=resolved_transit,
        )
    if os.environ.get(ACCESS_PROFILE_ENV_VAR, "").strip() == "osm_heuristic_demo" and loaded_package is None:
        from .demo_access import load_osm_heuristic_demo_graphs

        return APIRuntime(
            ready=True,
            graphs=load_osm_heuristic_demo_graphs(),
            pois=resolved_pois,
            transit_network=resolved_transit,
            access_profile="osm_heuristic_demo",
        )
    pkg = loaded_package
    if pkg is None:
        target_dir = graph_dir or DEFAULT_GRAPH_DIR
        try:
            pkg = load_package(target_dir)
        except Exception as exc:  # noqa: BLE001 - readiness reports unavailable without crashing app
            LOGGER.warning("graph_load_failed dir=%s error=%s", target_dir, type(exc).__name__)
            return APIRuntime(ready=False, pois=resolved_pois, transit_network=resolved_transit, error_reason="graph_unavailable")
    graphs = {mode: graph_from_package(pkg, mode) for mode in ("foot", "motorcycle", "motorcar")}
    return APIRuntime(
        ready=True,
        package=pkg,
        graphs=graphs,
        pois=resolved_pois,
        transit_network=resolved_transit,
    )


def create_app(
    *,
    graph_dir: Path | None = None,
    loaded_package: LoadedPackage | None = None,
    routing_graphs: dict[str, RoutingGraph] | None = None,
    pois: Sequence[POIItem] | None = None,
    transit_network: Any = None,
    cors_origins: Sequence[str] | None = None,
) -> FastAPI:
    """Create configured FastAPI app; loads graph artifacts once during lifespan."""

    resolved_cors_origins = _resolve_cors_origins(cors_origins)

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
    # Register CORS before the request-id middleware so every response
    # (including preflight OPTIONS) still receives X-Request-ID.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
        max_age=600,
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
            is_demo = rt.access_profile == "osm_heuristic_demo"
            modes.append(
                ModeCoverage(
                    mode=mode,
                    allowed_edges=allowed,
                    routable=allowed > 0,
                    status=(
                        "ok_osm_heuristic_demo"
                        if (allowed > 0 and is_demo)
                        else ("ready" if allowed > 0 else "no_allowed_edges")
                    ),
                )
            )
        is_demo = rt.access_profile == "osm_heuristic_demo"
        schema_ver = (
            "osm-heuristic-demo-1"
            if is_demo
            else (str(rt.package.manifest.get("schema_version", "phase3-graph-package-1")) if rt.package else "phase4-routing-1")
        )
        limitations = (
            [
                "CHẾ ĐỘ DEMO: quyền lưu thông suy từ thẻ highway= OSM mặc định (loại construction/proposed), CHƯA xác minh thực địa E2/VNU.",
                *DEFAULT_LIMITATIONS[1:],
            ]
            if is_demo
            else DEFAULT_LIMITATIONS
        )
        return MetadataResponse(
            dataset_id=rt.dataset_id,
            snapshot_id=rt.snapshot_id,
            schema_version=schema_ver,
            coverage=(
                "VNU-HNU Hoa Lac campus (OSM heuristic demo — NOT field-verified)"
                if is_demo
                else "VNU-HNU Hoa Lac campus (provisional buffer candidate)"
            ),
            modes=modes,
            pois_count=len(rt.pois),
            limitations=limitations,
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
        snap_src = snap_point_to_graph(graph, body.origin.lon, body.origin.lat, max_snap_m=body.max_snap_m)
        snap_dst = snap_point_to_graph(graph, body.destination.lon, body.destination.lat, max_snap_m=body.max_snap_m)
        snap_ms = round((time.perf_counter() - t_snap) * 1000.0, 3)
        if not snap_src.ok or not snap_dst.ok or snap_src.node_id is None or snap_dst.node_id is None:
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
        src_node, dst_node = snap_src.node_id, snap_dst.node_id
        snap_warnings = [w for w in (snap_src.warning, snap_dst.warning) if w]

        opts: dict[str, Any] = {}
        if body.max_overlap is not None:
            opts["max_overlap"] = body.max_overlap
        if body.avoid_area is not None:
            opts["avoid_area"] = body.avoid_area.model_dump()

        alt_idx = (
            rt.get_alt_index(body.mode, body.objective, graph)
            if body.algorithm == "alt"
            else None
        )
        ch_idx = (
            rt.get_ch_index(body.mode, body.objective, graph)
            if body.algorithm == "ch"
            else None
        )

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
            alt_index=alt_idx,
            ch_index=ch_idx,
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
            search_trace=_enrich_search_trace(payload.get("search_trace"), graph),
            warnings=[*snap_warnings, *payload["warnings"]],
            assumptions=DEFAULT_LIMITATIONS,
            timing_ms={"total_ms": elapsed, "snap_ms": snap_ms, "engine_ms": engine_ms},
        )

    def _resolve_stop_id(network: Any, query_text: str) -> str:
        stops = getattr(network, "stops", None) or {}
        if isinstance(stops, dict) and query_text in stops:
            return query_text
        norm_q = _normalize_vi(query_text)
        if isinstance(stops, dict):
            for sid, stop in stops.items():
                name = getattr(stop, "stop_name", "") or (stop.get("stop_name", "") if isinstance(stop, dict) else "")
                if name and _normalize_vi(str(name)) == norm_q:
                    return str(sid)
            for sid, stop in stops.items():
                name = getattr(stop, "stop_name", "") or (stop.get("stop_name", "") if isinstance(stop, dict) else "")
                if name and norm_q and norm_q in _normalize_vi(str(name)):
                    return str(sid)
        return query_text

    def _attach_transit_geometry(network: Any, journey_dict: dict[str, Any]) -> dict[str, Any]:
        stops = getattr(network, "stops", None)
        if not isinstance(stops, dict):
            return journey_dict
        coords: list[list[float]] = []
        for sid in journey_dict.get("stops", ()):
            stop = stops.get(sid)
            if stop is None:
                continue
            lat = getattr(stop, "lat", None)
            lon = getattr(stop, "lon", None)
            if lat is not None and lon is not None:
                coords.append([float(lon), float(lat)])
        if len(coords) >= 2:
            journey_dict["geometry"] = {"type": "LineString", "coordinates": coords}
        return journey_dict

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
        src_stop = _resolve_stop_id(rt.transit_network, body.source)
        dst_stop = _resolve_stop_id(rt.transit_network, body.target)
        journey = plan_transit_journey(
            rt.transit_network,
            source=src_stop,
            target=dst_stop,
            departure_time=body.departure_time,
            service_date=body.service_date,
            transfer_model=rt.transfer_model,
        )
        journey_dict = _attach_transit_geometry(rt.transit_network, journey.to_dict())
        return TransitAPIResponse(
            request_id=req_id,
            status="ok" if journey.found else "no_route",
            reason="" if journey.found else "unreachable",
            found=journey.found,
            journey=journey_dict,
            warnings=["GTFS World Bank Hà Nội 2018 là dữ liệu lịch sử, không phải lịch 2026."],
        )

    return application


app = create_app()
