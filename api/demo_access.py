"""Opt-in OSM highway-tag heuristic graph loader for live campus demos.

NEVER modifies data/derived/access-decisions.csv (which remains 100% fail-closed
`unknown`). Activated only when HOLAROUTE_ACCESS_PROFILE=osm_heuristic_demo.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from engine.routing import RoutingGraph, graph_from_weight_edges

DEFAULT_TOPOLOGY_NODES = Path("data/processed/hoa-lac-topology-nodes.geojson")
DEFAULT_TOPOLOGY_EDGES = Path("data/processed/hoa-lac-topology-edges.geojson")

DEMO_PROFILE_NAME = "osm_heuristic_demo"
EXCLUDED_HIGHWAYS = frozenset({"construction", "proposed"})

MODE_HIGHWAYS: dict[str, frozenset[str]] = {
    "foot": frozenset(
        {"footway", "path", "cycleway", "residential", "service", "tertiary", "tertiary_link", "track", "unclassified"}
    ),
    "motorcycle": frozenset({"residential", "service", "tertiary", "tertiary_link", "unclassified", "track"}),
    "motorcar": frozenset({"residential", "service", "tertiary", "tertiary_link", "unclassified"}),
}
MODE_SPEED_MPS: dict[str, float] = {
    "foot": 1.4,
    "motorcycle": 8.33,
    "motorcar": 11.11,
}


def _parse_tags(raw: Any) -> dict[str, str]:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return {}
    if not isinstance(raw, dict):
        return {}
    return {str(k): str(v) for k, v in raw.items()}


_RESTRICTED_ACCESS_VALUES = frozenset({"no", "private"})


def _is_blocked(tags: dict[str, str], mode: str) -> bool:
    if tags.get("access") in _RESTRICTED_ACCESS_VALUES:
        return True
    if mode == "foot":
        return tags.get("foot") in _RESTRICTED_ACCESS_VALUES
    if tags.get("motor_vehicle") in _RESTRICTED_ACCESS_VALUES:
        return True
    return tags.get(mode) in _RESTRICTED_ACCESS_VALUES


def _resolve_oneway(tags: dict[str, str], mode: str) -> str:
    if mode == "foot":
        return tags.get("oneway:foot", "")
    specific = tags.get(f"oneway:{mode}")
    if specific:
        return specific
    motor = tags.get("oneway:motor_vehicle")
    if motor:
        return motor
    return tags.get("oneway", "")


def load_osm_heuristic_demo_graphs(
    nodes_path: Path = DEFAULT_TOPOLOGY_NODES,
    edges_path: Path = DEFAULT_TOPOLOGY_EDGES,
) -> dict[str, RoutingGraph]:
    """Build 3 mode graphs from verified VNU topology GeoJSON using OSM defaults."""
    nodes_doc = json.loads(nodes_path.read_text(encoding="utf-8"))
    edges_doc = json.loads(edges_path.read_text(encoding="utf-8"))

    coords: dict[str, tuple[float, float]] = {}
    for feat in nodes_doc.get("features", ()):
        nid = str(feat["properties"]["topology_node_id"])
        lon, lat = feat["geometry"]["coordinates"][:2]
        coords[nid] = (float(lon), float(lat))

    graphs: dict[str, RoutingGraph] = {}
    for mode, allowed_hw in MODE_HIGHWAYS.items():
        speed = MODE_SPEED_MPS[mode]
        edge_list: list[dict[str, Any]] = []
        used_nodes: set[str] = set()

        for idx, feat in enumerate(edges_doc.get("features", ())):
            props = feat["properties"]
            hw = str(props.get("highway") or "")
            if hw in EXCLUDED_HIGHWAYS or hw not in allowed_hw:
                continue
            tags = _parse_tags(props.get("tags_json"))
            if _is_blocked(tags, mode):
                continue
            u = str(props["from_node_id"])
            v = str(props["to_node_id"])
            if u not in coords or v not in coords or u == v:
                continue
            length_m = float(props.get("length_m") or 0.0)
            if length_m <= 0.0:
                continue
            time_s = length_m / speed
            osm_id = str(props.get("osm_id", ""))
            part_id = props.get("part_id", 0)
            oneway = _resolve_oneway(tags, mode)

            if oneway != "-1":
                edge_list.append(
                    {
                        "id": f"{osm_id}:{part_id}:{idx}:f",
                        "from": u,
                        "to": v,
                        "length_m": length_m,
                        "time_s": time_s,
                        "source_ref": osm_id,
                        "access_state": "allowed",
                        "evidence_status": "osm_tag_heuristic_demo",
                    }
                )
            if oneway not in ("yes", "true", "1"):
                edge_list.append(
                    {
                        "id": f"{osm_id}:{part_id}:{idx}:b",
                        "from": v,
                        "to": u,
                        "length_m": length_m,
                        "time_s": time_s,
                        "source_ref": osm_id,
                        "access_state": "allowed",
                        "evidence_status": "osm_tag_heuristic_demo",
                    }
                )
            used_nodes.add(u)
            used_nodes.add(v)

        graphs[mode] = graph_from_weight_edges(
            dataset_id="hoa-lac-demo",
            snapshot_id="osm-heuristic-2026-12-14",
            nodes=sorted(used_nodes),
            edges=edge_list,
            coords={nid: coords[nid] for nid in used_nodes},
            crs="EPSG:4326",
            mode=mode,
        )
    return graphs
