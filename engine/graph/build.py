"""Build the canonical directed road graph from normalized source ways."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from engine.graph.access.policy import (
    MODES,
    combine_barrier,
    evaluate_barrier,
    evaluate_way,
    is_current_horizon_highway,
)
from engine.graph.model import (
    Edge,
    Graph,
    GraphInvariantError,
    Node,
    POI,
    VirtualSnapNode,
    utm_length_m,
)


@dataclass(frozen=True, slots=True)
class SourceWay:
    osm_way_id: int
    node_ids: tuple[int, ...]
    lon_lats: tuple[tuple[float, float], ...]
    tags: Mapping[str, str]
    evidence_status: str = "unknown"


@dataclass(frozen=True, slots=True)
class GraphBuildResult:
    graph: Graph
    dropped_ways: tuple[tuple[str, str], ...]


def load_inventory_ways(path: str | Path) -> tuple[list[SourceWay], str]:
    """Read ``roads-inventory.csv`` rows into SourceWay records with raw tags."""
    source = Path(path)
    ways: list[SourceWay] = []
    with source.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            osm_way_id = int(row["osm_way_id"])
            node_ids = tuple(int(value) for value in json.loads(row["node_ids"]))
            geometry = json.loads(row["geometry_wgs84"])
            if geometry.get("type") != "LineString":
                raise ValueError(f"way {osm_way_id}: geometry must be LineString")
            coords = tuple((float(lon), float(lat)) for lon, lat in geometry["coordinates"])
            if len(coords) != len(node_ids):
                raise ValueError(f"way {osm_way_id}: geometry and node_ids length mismatch")
            raw_tags = json.loads(row.get("raw_tags_json") or "{}")
            tags = {str(key): str(value) for key, value in raw_tags.items() if value is not None}
            for column in _TAG_COLUMNS:
                value = (row.get(column) or "").strip()
                if value and column not in tags:
                    tags[column] = value
            if row.get("provenance_status"):
                tags.setdefault("provenance_status", row["provenance_status"].strip())
            ways.append(
                SourceWay(
                    osm_way_id=osm_way_id,
                    node_ids=node_ids,
                    lon_lats=coords,
                    tags=tags,
                    evidence_status=(row.get("provenance_status") or "unknown").strip(),
                )
            )
    return ways, source.name


_TAG_COLUMNS = (
    "highway",
    "oneway",
    "access",
    "foot",
    "vehicle",
    "motor_vehicle",
    "motorcycle",
    "motorcar",
    "access:conditional",
    "foot:conditional",
    "vehicle:conditional",
    "motor_vehicle:conditional",
    "motorcycle:conditional",
    "motorcar:conditional",
    "bridge",
    "tunnel",
    "layer",
    "maxspeed",
    "construction",
    "surface",
    "smoothness",
    "ford",
    "service",
)


def layer_from_tags(tags: Mapping[str, str]) -> int:
    raw_layer = (tags.get("layer") or "").strip()
    if raw_layer:
        try:
            return int(round(float(raw_layer)))
        except ValueError:
            pass
    if (tags.get("bridge") or "").strip().lower() in {
        "yes",
        "viaduct",
        "boardwalk",
        "aqueduct",
    }:
        return 1
    if (tags.get("tunnel") or "").strip().lower() in {"yes", "building_passage"}:
        return -1
    return 0


def build_graph(
    ways: Sequence[SourceWay],
    *,
    dataset_id: str,
    snapshot_id: str,
    verified_access: bool = False,
    barrier_nodes: Mapping[int, Mapping[str, str]] | None = None,
    valid_entrance_nodes: Sequence[int] = (),
    pois: Sequence[POI] = (),
    virtual_snap_nodes: Sequence[VirtualSnapNode] = (),
) -> GraphBuildResult:
    """Build canonical graph from ways; non-current ways are dropped and reported."""
    if not ways:
        raise GraphInvariantError("at least one source way is required")
    barriers = barrier_nodes or {}
    entrances = set(valid_entrance_nodes)
    graph = Graph(dataset_id=dataset_id, snapshot_id=snapshot_id)
    dropped: list[tuple[str, str]] = []

    current_ways: list[SourceWay] = []
    for way in ways:
        _validate_way(way)
        if not is_current_horizon_highway(way.tags):
            reason = (
                "PLANNED_2019_EXCLUDED"
                if (way.tags.get("provenance_status") or "").strip().lower() == "planned_2019"
                else "HIGHWAY_NOT_CURRENT"
            )
            dropped.append((f"osm:way/{way.osm_way_id}", reason))
            continue
        current_ways.append(way)

    usage: dict[int, int] = {}
    for way in current_ways:
        for node_id in set(way.node_ids):
            usage[node_id] = usage.get(node_id, 0) + 1

    for way in current_ways:
        for index, node_id in enumerate(way.node_ids):
            lon, lat = way.lon_lats[index]
            node_ref = f"osm:node/{node_id}"
            kind = _node_kind(way, index, node_id, usage, barriers)
            layer = layer_from_tags(way.tags)
            node = Node(
                id=node_ref,
                lon=lon,
                lat=lat,
                kind=kind,
                layer=layer,
                source_ref=node_ref,
                evidence_status=way.evidence_status,
                snappable=True,
            )
            existing = graph.nodes.get(node_ref)
            if existing is None:
                graph.nodes[node_ref] = node
            elif existing.lon != lon or existing.lat != lat:
                raise GraphInvariantError(
                    f"node {node_ref} has conflicting coordinates across ways"
                )
            elif layer > existing.layer:
                # Node layer is the highest incident way layer; edge.layer stays authoritative.
                graph.nodes[node_ref] = Node(
                    id=existing.id,
                    lon=existing.lon,
                    lat=existing.lat,
                    kind=existing.kind,
                    layer=layer,
                    source_ref=existing.source_ref,
                    evidence_status=existing.evidence_status,
                    snappable=existing.snappable,
                )

    for way in current_ways:
        _add_way_edges(graph, way, verified_access, barriers, entrances)

    for poi in pois:
        if poi.id in graph.pois:
            raise GraphInvariantError(f"duplicate POI {poi.id}")
        graph.pois[poi.id] = poi
    for snap in virtual_snap_nodes:
        if snap.id in graph.virtual_snap_nodes:
            raise GraphInvariantError(f"duplicate virtual snap node {snap.id}")
        graph.virtual_snap_nodes[snap.id] = snap

    graph.validate()
    return GraphBuildResult(graph=graph, dropped_ways=tuple(dropped))


def _add_way_edges(
    graph: Graph,
    way: SourceWay,
    verified_access: bool,
    barriers: Mapping[int, Mapping[str, str]],
    entrances: set[int],
) -> None:
    layer = layer_from_tags(way.tags)
    way_barrier = _barrier_tags(way.tags)
    base_decisions = evaluate_way(way.tags, verified_access=verified_access)
    for segment in range(len(way.node_ids) - 1):
        from_id, to_id = way.node_ids[segment], way.node_ids[segment + 1]
        from_ref, to_ref = f"osm:node/{from_id}", f"osm:node/{to_id}"
        forward_geom = ((way.lon_lats[segment]), (way.lon_lats[segment + 1]))
        length_m = utm_length_m(forward_geom)
        for direction in (1, -1):
            start = from_ref if direction == 1 else to_ref
            end = to_ref if direction == 1 else from_ref
            geometry = forward_geom if direction == 1 else forward_geom[::-1]
            decision_direction = "forward" if direction == 1 else "backward"
            access: dict[str, Any] = {}
            for mode in MODES:
                decision = base_decisions[mode][decision_direction]
                for node_id in (from_id, to_id):
                    node_barrier = barriers.get(node_id)
                    if node_barrier is not None:
                        barrier = evaluate_barrier(
                            node_barrier,
                            mode,
                            decision_direction,
                            has_valid_entrance=node_id in entrances,
                        )
                        decision = combine_barrier(decision, barrier)
                if way_barrier is not None:
                    barrier = evaluate_barrier(
                        way_barrier,
                        mode,
                        decision_direction,
                        has_valid_entrance=any(node in entrances for node in (from_id, to_id)),
                    )
                    decision = combine_barrier(decision, barrier)
                access[mode] = decision
            edge_id = f"osm:way/{way.osm_way_id}#seg/{segment}:{'f' if direction == 1 else 'b'}"
            graph.edges[edge_id] = Edge(
                id=edge_id,
                from_node=start,
                to_node=end,
                geometry=geometry,
                source_way_ids=(f"osm:way/{way.osm_way_id}",),
                direction=direction,
                layer=layer,
                length_m=length_m,
                access=access,
                segment=segment,
                evidence_status=way.evidence_status,
                source_ref=f"osm:way/{way.osm_way_id}#seg/{segment}",
            )


def _barrier_tags(tags: Mapping[str, str]) -> dict[str, str] | None:
    barrier = (tags.get("barrier") or "").strip()
    if not barrier:
        return None
    return {
        key: str(value)
        for key, value in tags.items()
        if key in {"barrier", "access", "foot", "vehicle", "motor_vehicle", "motorcycle", "motorcar"}
    }


def _node_kind(
    way: SourceWay,
    index: int,
    node_id: int,
    usage: Mapping[int, int],
    barriers: Mapping[int, Mapping[str, str]],
) -> str:
    if node_id in barriers:
        return "access_point"
    if usage.get(node_id, 0) > 1:
        return "intersection"
    if index in (0, len(way.node_ids) - 1):
        return "endpoint"
    return "connector"


def _validate_way(way: SourceWay) -> None:
    if not isinstance(way.osm_way_id, int) or way.osm_way_id <= 0:
        raise ValueError(f"invalid OSM way id {way.osm_way_id!r}")
    if len(way.node_ids) < 2 or len(way.node_ids) != len(way.lon_lats):
        raise ValueError(f"way {way.osm_way_id}: node_ids and lon_lats must have equal length >= 2")
    if any(node <= 0 for node in way.node_ids):
        raise ValueError(f"way {way.osm_way_id}: invalid OSM node id")
    if any(a == b for a, b in zip(way.node_ids, way.node_ids[1:])):
        raise ValueError(f"way {way.osm_way_id}: repeats consecutive node id")
    if any(a == b for a, b in zip(way.lon_lats, way.lon_lats[1:])):
        raise ValueError(f"way {way.osm_way_id}: repeats consecutive coordinate")
    for lon, lat in way.lon_lats:
        if not (-180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0):
            raise ValueError(f"way {way.osm_way_id}: coordinate outside WGS84 range")
