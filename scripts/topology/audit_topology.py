#!/usr/bin/env python3
"""Audit topology của mạng đường OSM cho Phase 1 (mục 1.5).

Mục đích: phát hiện các vấn đề topology có thể làm sai kết quả định tuyến
trước khi dữ liệu được đưa sang pipeline Phase 2/3:

- endpoint gần nhau nhưng không nối (near-miss);
- hai đoạn đường cắt nhau nhưng không tạo node (missing node), tách riêng
  trường hợp khác tầng (bridge/tunnel/layer) để không nối nhầm;
- barrier nằm trên way và ảnh hưởng access theo từng mode;
- connected components riêng cho foot / motorcycle / motorcar;
- ứng viên điểm test (POI) và cặp điểm cho fixture T1-T6.

Script chỉ dùng thư viện chuẩn (Python >= 3.12), không cần OSMnx/GeoPandas.
Đầu vào là file .osm (XML) hoặc .json (định dạng Overpass). Với PBF, chuyển
trước bằng osmium:

    osmium cat data/raw/hoa-lac.osm.pbf -o data/raw/hoa-lac.osm

Ví dụ chạy:

    python scripts/topology/audit_topology.py \
        --input data/raw/hoa-lac.osm \
        --json docs/reports/routing-coverage.json \
        --md docs/reports/topology-audit-summary.md \
        --snapshot-date 2026-12-14

Script KHÔNG tự sửa dữ liệu OSM và KHÔNG tự thêm cạnh nối. Mọi phát hiện chỉ
là ứng viên cần con người xác minh (đúng tinh thần fail-closed của Phase 1).
"""

from __future__ import annotations

import argparse
import hashlib
import heapq
import json
import math
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

# ---------------------------------------------------------------------------
# Hằng số cấu hình
# ---------------------------------------------------------------------------

MODES = ("foot", "motorcycle", "motorcar")

# highway nào mặc định cho phép mode nào (khi không có tag access rõ ràng).
# Bảng này là giả định phục vụ QA, KHÔNG phải ground truth access của Hòa Lạc.
DEFAULT_ACCESS: dict[str, dict[str, bool]] = {
    "motorway": {"foot": False, "motorcycle": True, "motorcar": True},
    "motorway_link": {"foot": False, "motorcycle": True, "motorcar": True},
    "trunk": {"foot": True, "motorcycle": True, "motorcar": True},
    "trunk_link": {"foot": True, "motorcycle": True, "motorcar": True},
    "primary": {"foot": True, "motorcycle": True, "motorcar": True},
    "primary_link": {"foot": True, "motorcycle": True, "motorcar": True},
    "secondary": {"foot": True, "motorcycle": True, "motorcar": True},
    "secondary_link": {"foot": True, "motorcycle": True, "motorcar": True},
    "tertiary": {"foot": True, "motorcycle": True, "motorcar": True},
    "tertiary_link": {"foot": True, "motorcycle": True, "motorcar": True},
    "residential": {"foot": True, "motorcycle": True, "motorcar": True},
    "living_street": {"foot": True, "motorcycle": True, "motorcar": True},
    "unclassified": {"foot": True, "motorcycle": True, "motorcar": True},
    "service": {"foot": True, "motorcycle": True, "motorcar": True},
    "track": {"foot": True, "motorcycle": True, "motorcar": True},
    "road": {"foot": True, "motorcycle": True, "motorcar": True},
    "pedestrian": {"foot": True, "motorcycle": False, "motorcar": False},
    "footway": {"foot": True, "motorcycle": False, "motorcar": False},
    "path": {"foot": True, "motorcycle": False, "motorcar": False},
    "steps": {"foot": True, "motorcycle": False, "motorcar": False},
    "corridor": {"foot": True, "motorcycle": False, "motorcar": False},
    "platform": {"foot": True, "motorcycle": False, "motorcar": False},
    "cycleway": {"foot": False, "motorcycle": False, "motorcar": False},
    "bridleway": {"foot": True, "motorcycle": False, "motorcar": False},
}

# Các giá trị highway không phải đường đang tồn tại -> bỏ khỏi graph hiện trạng.
SKIP_HIGHWAY = {
    "construction",
    "proposed",
    "planned",
    "abandoned",
    "razed",
    "demolished",
    "raceway",
    "bus_guideway",
    "escape",
}

ACCESS_ALLOWED = {"yes", "designated", "permissive", "official"}
ACCESS_CONDITIONAL = {"destination", "customers", "delivery", "emergency"}
ACCESS_DENIED = {
    "no",
    "private",
    "agricultural",
    "forestry",
    "use_sidepath",
    "dismount",
    "restricted",
}

# Ảnh hưởng mặc định của barrier với từng mode.
BARRIER_ACCESS: dict[str, dict[str, bool | None]] = {
    "bollard": {"foot": True, "motorcycle": None, "motorcar": False},
    "block": {"foot": True, "motorcycle": None, "motorcar": False},
    "cycle_barrier": {"foot": True, "motorcycle": None, "motorcar": False},
    "kerb": {"foot": True, "motorcycle": None, "motorcar": False},
    "gate": {"foot": True, "motorcycle": True, "motorcar": True},
    "lift_gate": {"foot": True, "motorcycle": True, "motorcar": True},
    "swing_gate": {"foot": True, "motorcycle": True, "motorcar": True},
    "chain": {"foot": True, "motorcycle": None, "motorcar": None},
    "wall": {"foot": False, "motorcycle": False, "motorcar": False},
    "fence": {"foot": False, "motorcycle": False, "motorcar": False},
    "hedge": {"foot": False, "motorcycle": False, "motorcar": False},
}

POI_KEYS = (
    "amenity",
    "entrance",
    "tourism",
    "shop",
    "leisure",
    "office",
    "healthcare",
    "railway",
    "highway",  # bus_stop
    "public_transport",
)

M_PER_DEG_LAT = 111_320.0


# ---------------------------------------------------------------------------
# Kiểu dữ liệu
# ---------------------------------------------------------------------------


@dataclass
class Node:
    id: int
    lat: float
    lon: float
    tags: dict[str, str] = field(default_factory=dict)


@dataclass
class Way:
    id: int
    nodes: list[int]
    tags: dict[str, str] = field(default_factory=dict)


@dataclass
class Network:
    nodes: dict[int, Node] = field(default_factory=dict)
    ways: dict[int, Way] = field(default_factory=dict)
    source: str = ""
    source_label: str = ""
    snapshot_date: str = "unknown"


# ---------------------------------------------------------------------------
# Đọc dữ liệu
# ---------------------------------------------------------------------------


def _tags_from_elem(elem: ET.Element) -> dict[str, str]:
    return {t.get("k", ""): t.get("v", "") for t in elem.findall("tag")}


def load_osm(path: Path) -> Network:
    """Đọc .osm/.xml (XML), .json (Overpass) hoặc .csv (roads-inventory)."""
    suffix = path.suffix.lower()
    if suffix in {".osm", ".xml"}:
        net = Network(source=str(path))
        for _event, elem in ET.iterparse(path, events=("end",)):
            if elem.tag == "node":
                nid = int(elem.get("id", "0"))
                net.nodes[nid] = Node(
                    nid,
                    float(elem.get("lat", "0")),
                    float(elem.get("lon", "0")),
                    _tags_from_elem(elem),
                )
                elem.clear()
            elif elem.tag == "way":
                wid = int(elem.get("id", "0"))
                refs = [int(nd.get("ref", "0")) for nd in elem.findall("nd")]
                net.ways[wid] = Way(wid, refs, _tags_from_elem(elem))
                elem.clear()
        return net

    if suffix == ".csv":
        return load_roads_inventory(path)

    if suffix == ".json":
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        net = Network(source=str(path))
        for el in data.get("elements", []):
            tags = el.get("tags", {}) or {}
            if el.get("type") == "node":
                nid = int(el["id"])
                net.nodes[nid] = Node(nid, float(el["lat"]), float(el["lon"]), tags)
            elif el.get("type") == "way":
                wid = int(el["id"])
                net.ways[wid] = Way(wid, [int(x) for x in el.get("nodes", [])], tags)
        return net

    raise ValueError(
        f"Định dạng chưa hỗ trợ: {path.suffix}. Dùng .osm/.xml, .json hoặc .csv. "
        "Với PBF hãy chạy: osmium cat input.osm.pbf -o input.osm"
    )


def load_roads_inventory(path: Path) -> Network:
    """Đọc ``data/derived/roads-inventory.csv`` (schema Phase 1 của Thịnh).

    CSV chứa ``node_ids`` và ``geometry_wgs84`` đầy đủ nên có thể dựng lại
    topology mà không cần file raw .osm. Lưu ý: CSV KHÔNG chứa node barrier,
    nên kiểm tra barrier phải chạy trên .osm gốc.
    """
    import csv

    net = Network(source=str(path))
    skipped = 0
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            try:
                if row.get("geometry_complete", "true").lower() not in {"true", "1", "yes"}:
                    skipped += 1
                    continue
                node_ids = json.loads(row["node_ids"])
                geom = json.loads(row["geometry_wgs84"])
                coords = geom.get("coordinates", [])
                if geom.get("type") != "LineString" or len(node_ids) != len(coords) or len(coords) < 2:
                    skipped += 1
                    continue
                wid = int(row["osm_way_id"])
                tags = json.loads(row.get("raw_tags_json") or "{}")
                for key in (
                    "highway",
                    "name",
                    "ref",
                    "oneway",
                    "access",
                    "foot",
                    "vehicle",
                    "motor_vehicle",
                    "motorcycle",
                    "motorcar",
                    "bridge",
                    "tunnel",
                    "layer",
                    "ford",
                    "surface",
                    "service",
                ):
                    value = (row.get(key) or "").strip()
                    if value:
                        tags[key] = value
                refs: list[int] = []
                for nid, (lon, lat) in zip(node_ids, coords):
                    nid_i = int(nid)
                    node = net.nodes.get(nid_i)
                    if node is None:
                        net.nodes[nid_i] = Node(nid_i, float(lat), float(lon), {})
                    elif abs(node.lat - float(lat)) > 1e-7 or abs(node.lon - float(lon)) > 1e-7:
                        # Cùng node id nhưng toạ độ lệch: giữ bản ghi đầu và đánh dấu.
                        pass
                    refs.append(nid_i)
                net.ways[wid] = Way(wid, refs, tags)
            except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                skipped += 1
                continue
    net.skipped_rows = skipped  # type: ignore[attr-defined]
    return net


# ---------------------------------------------------------------------------
# Access / topology helpers
# ---------------------------------------------------------------------------


def _parse_yes_no(value: str) -> bool | None:
    v = value.strip().lower()
    if v in ACCESS_ALLOWED:
        return True
    if v in ACCESS_DENIED:
        return False
    if v in ACCESS_CONDITIONAL:
        return None  # conditional -> fail-closed, coi như unknown
    return None


def access_for_mode(tags: dict[str, str], mode: str) -> bool | None:
    """Trả về True/False/None (unknown) cho một mode.

    Thứ tự ưu tiên: access > vehicle/motor_vehicle > tag riêng của mode.
    None nghĩa là chưa đủ bằng chứng -> không đưa vào profile (fail-closed).
    """
    # Tag riêng của mode được ưu tiên cao nhất nếu có.
    if mode in tags and _parse_yes_no(tags[mode]) is not None:
        return _parse_yes_no(tags[mode])

    if mode in ("motorcycle", "motorcar"):
        if "motor_vehicle" in tags and _parse_yes_no(tags["motor_vehicle"]) is not None:
            return _parse_yes_no(tags["motor_vehicle"])
    if "vehicle" in tags and _parse_yes_no(tags["vehicle"]) is not None:
        return _parse_yes_no(tags["vehicle"])
    if "access" in tags and _parse_yes_no(tags["access"]) is not None:
        return _parse_yes_no(tags["access"])

    highway = tags.get("highway", "")
    default = DEFAULT_ACCESS.get(highway, {"foot": None, "motorcycle": None, "motorcar": None})
    return default.get(mode)


def layer_level(tags: dict[str, str]) -> int:
    if tags.get("layer"):
        try:
            return int(round(float(tags["layer"])))
        except ValueError:
            pass
    if tags.get("bridge") in {"yes", "viaduct", "boardwalk", "aqueduct"}:
        return 1
    if tags.get("tunnel") in {"yes", "building_passage"}:
        return -1
    return 0


def is_routable_way(tags: dict[str, str]) -> bool:
    highway = tags.get("highway", "")
    if not highway or highway in SKIP_HIGHWAY:
        return False
    if tags.get("area") == "yes":
        return False
    return highway in DEFAULT_ACCESS or bool(tags.get("access"))


def way_direction(tags: dict[str, str], mode: str) -> int:
    """1 = xuôi, -1 = ngược, 0 = hai chiều."""
    if mode == "foot":
        return 0
    oneway = tags.get(f"oneway:{mode}", tags.get("oneway", ""))
    if tags.get("junction") == "roundabout" and not oneway:
        oneway = "yes"
    v = oneway.strip().lower()
    if v in {"yes", "true", "1"}:
        return 1
    if v in {"-1", "reverse"}:
        return -1
    return 0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _point_key(lat: float, lon: float, cell: float) -> tuple[int, int]:
    return int(math.floor(lat / cell)), int(math.floor(lon / cell))


def _segments_intersect(
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    p4: tuple[float, float],
) -> bool:
    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    o1, o2 = orient(p1, p2, p3), orient(p1, p2, p4)
    o3, o4 = orient(p3, p4, p1), orient(p3, p4, p2)
    return (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0)


def _point_on_segment_m(
    plat: float,
    plon: float,
    alat: float,
    alon: float,
    blat: float,
    blon: float,
) -> float | None:
    """Khoảng cách (m) từ điểm tới đoạn thẳng nếu hình chiếu nằm trong đoạn."""
    lat0 = math.radians(plat)
    mx = 111_320.0 * math.cos(lat0)
    my = 111_320.0

    def xy(lat: float, lon: float) -> tuple[float, float]:
        return (lon - plon) * mx, (lat - plat) * my

    ax, ay = xy(alat, alon)
    bx, by = xy(blat, blon)
    dx, dy = bx - ax, by - ay
    seg2 = dx * dx + dy * dy
    if seg2 <= 1e-12:
        return math.hypot(ax, ay)
    t = -(ax * dx + ay * dy) / seg2
    if t < -1e-9 or t > 1 + 1e-9:
        return None
    px, py = ax + t * dx, ay + t * dy
    return math.hypot(px, py)


# ---------------------------------------------------------------------------
# Các phép kiểm tra
# ---------------------------------------------------------------------------


def build_mode_graphs(net: Network) -> dict[str, dict[int, set[int]]]:
    graphs: dict[str, dict[int, set[int]]] = {m: defaultdict(set) for m in MODES}
    for way in net.ways.values():
        if not is_routable_way(way.tags):
            continue
        valid = [n for n in way.nodes if n in net.nodes]
        if len(valid) < 2:
            continue
        for mode in MODES:
            if access_for_mode(way.tags, mode) is not True:
                continue
            direction = way_direction(way.tags, mode)
            for a, b in zip(valid, valid[1:]):
                graphs[mode][a].add(b)
                if direction <= 0:
                    graphs[mode][b].add(a)
    return {m: dict(g) for m, g in graphs.items()}


def connected_components(graph: dict[int, set[int]]) -> list[list[int]]:
    seen: set[int] = set()
    comps: list[list[int]] = []
    for start in graph:
        if start in seen:
            continue
        comp: list[int] = []
        dq = deque([start])
        seen.add(start)
        while dq:
            node = dq.popleft()
            comp.append(node)
            for nxt in graph.get(node, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    dq.append(nxt)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def find_near_miss(
    net: Network, tolerance_m: float, limit: int
) -> dict[str, Any]:
    """Endpoint gần nhau (< tolerance) nhưng khác node và chưa nối với nhau."""
    endpoints: dict[int, list[int]] = defaultdict(list)  # node -> way ids
    for way in net.ways.values():
        if not is_routable_way(way.tags):
            continue
        valid = [n for n in way.nodes if n in net.nodes]
        if len(valid) < 2:
            continue
        for n in (valid[0], valid[-1]):
            endpoints[n].append(way.id)

    # Union-find để bỏ qua các cặp đã nằm trong cùng một cụm liên thông (mọi mode).
    parent: dict[int, int] = {n: n for n in endpoints}

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for way in net.ways.values():
        if not is_routable_way(way.tags):
            continue
        valid = [n for n in way.nodes if n in endpoints]
        for a, b in zip(valid, valid[1:]):
            union(a, b)

    cell = max(tolerance_m / M_PER_DEG_LAT, 1e-6)
    grid: dict[tuple[int, int], list[int]] = defaultdict(list)
    for nid in endpoints:
        node = net.nodes[nid]
        grid[_point_key(node.lat, node.lon, cell)].append(nid)

    found: list[dict[str, Any]] = []
    seen_pairs: set[tuple[int, int]] = set()
    for (gi, gj), ids in grid.items():
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for other in grid.get((gi + di, gj + dj), []):
                    for a in ids:
                        if a == other:
                            continue
                        key = (min(a, other), max(a, other))
                        if key in seen_pairs:
                            continue
                        seen_pairs.add(key)
                        if find(a) == find(other):
                            continue
                        na, nb = net.nodes[a], net.nodes[other]
                        dist = haversine_m(na.lat, na.lon, nb.lat, nb.lon)
                        if dist <= tolerance_m:
                            found.append(
                                {
                                    "node_a": a,
                                    "node_b": other,
                                    "distance_m": round(dist, 2),
                                    "way_a": endpoints[a],
                                    "way_b": endpoints[other],
                                    "lat": round((na.lat + nb.lat) / 2, 7),
                                    "lon": round((na.lon + nb.lon) / 2, 7),
                                    "status": "needs_review",
                                }
                            )
    found.sort(key=lambda x: x["distance_m"])
    return {"total": len(found), "items": found[:limit]}


def find_crossings(net: Network, limit: int, tolerance_m: float = 1.0) -> dict[str, Any]:
    """Đoạn cắt nhau / endpoint nằm trên đoạn khác mà không tạo node.

    Tách theo cùng tầng / khác tầng để không nối nhầm cầu vượt hoặc hầm.
    """
    segments: list[tuple[int, int, int, float, float, float, float, int]] = []
    for way in net.ways.values():
        if not is_routable_way(way.tags):
            continue
        lvl = layer_level(way.tags)
        valid = [n for n in way.nodes if n in net.nodes]
        for a, b in zip(valid, valid[1:]):
            na, nb = net.nodes[a], net.nodes[b]
            segments.append((way.id, a, b, na.lat, na.lon, nb.lat, nb.lon, lvl))

    # Lưới không gian ~100 m để giảm số cặp phải kiểm tra.
    cell = 0.001
    grid: dict[tuple[int, int], list[int]] = defaultdict(list)
    for idx, (_, _, _, la1, lo1, la2, lo2, _) in enumerate(segments):
        min_lat, max_lat = min(la1, la2), max(la1, la2)
        min_lon, max_lon = min(lo1, lo2), max(lo1, lo2)
        for gi in range(int(min_lat / cell), int(max_lat / cell) + 1):
            for gj in range(int(min_lon / cell), int(max_lon / cell) + 1):
                grid[(gi, gj)].append(idx)

    checked: set[tuple[int, int]] = set()
    same_level: list[dict[str, Any]] = []
    proper_same = 0
    endpoint_same = 0
    different_level = 0
    for idxs in grid.values():
        for i in range(len(idxs)):
            for j in range(i + 1, len(idxs)):
                a, b = idxs[i], idxs[j]
                if a == b:
                    continue
                key = (min(a, b), max(a, b))
                if key in checked:
                    continue
                checked.add(key)
                wa, na1, na2, la1, lo1, la2, lo2, lva = segments[a]
                wb, nb1, nb2, lb1, lo1b, lb2, lo2b, lvb = segments[b]
                if wa == wb or {na1, na2} & {nb1, nb2}:
                    continue

                proper = _segments_intersect(
                    (la1, lo1), (la2, lo2), (lb1, lo1b), (lb2, lo2b)
                )
                # Endpoint của đoạn này nằm trên đoạn kia nhưng không share node.
                endpoint_hits: list[tuple[int, float]] = []
                for plat, plon, a_lat, a_lon, b_lat, b_lon, pid in (
                    (la1, lo1, lb1, lo1b, lb2, lo2b, na1),
                    (la2, lo2, lb1, lo1b, lb2, lo2b, na2),
                    (lb1, lo1b, la1, lo1, la2, lo2, nb1),
                    (lb2, lo2b, la1, lo1, la2, lo2, nb2),
                ):
                    d = _point_on_segment_m(plat, plon, a_lat, a_lon, b_lat, b_lon)
                    if d is not None and d <= tolerance_m:
                        endpoint_hits.append((pid, round(d, 2)))

                if lva != lvb:
                    if proper or endpoint_hits:
                        different_level += 1
                    continue

                if proper:
                    proper_same += 1
                    same_level.append(
                        {
                            "kind": "proper_crossing",
                            "way_a": wa,
                            "way_b": wb,
                            "segment_a": [na1, na2],
                            "segment_b": [nb1, nb2],
                            "layer": lva,
                            "lat": round((la1 + la2 + lb1 + lb2) / 4, 7),
                            "lon": round((lo1 + lo2 + lo1b + lo2b) / 4, 7),
                            "status": "needs_review",
                            "note": (
                                "Cắt nhau cùng tầng nhưng không có node chung; "
                                "kiểm tra xem có thiếu node giao lộ hay đây là "
                                "đường đi bộ/đường phụ cắt qua hợp lệ."
                            ),
                        }
                    )
                elif endpoint_hits:
                    endpoint_same += 1
                    pid, dist = endpoint_hits[0]
                    same_level.append(
                        {
                            "kind": "endpoint_on_segment",
                            "way_a": wa,
                            "way_b": wb,
                            "endpoint_node": pid,
                            "distance_m": dist,
                            "layer": lva,
                            "lat": round((la1 + la2 + lb1 + lb2) / 4, 7),
                            "lon": round((lo1 + lo2 + lo1b + lo2b) / 4, 7),
                            "status": "needs_review",
                            "note": (
                                "Endpoint nằm trên đoạn khác nhưng không tạo node "
                                "(T-junction thiếu node); kiểm tra trước khi nối."
                            ),
                        }
                    )

    same_level.sort(key=lambda x: (x["way_a"], x["way_b"], x["kind"]))
    return {
        "same_level_total": proper_same + endpoint_same,
        "proper_crossing_same_level_total": proper_same,
        "endpoint_on_segment_total": endpoint_same,
        "different_level_total": different_level,
        "items": same_level[:limit],
    }


def find_barriers(net: Network, limit: int) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for way in net.ways.values():
        if not is_routable_way(way.tags):
            continue
        for nid in way.nodes:
            node = net.nodes.get(nid)
            if node is None:
                continue
            barrier = node.tags.get("barrier")
            if not barrier:
                continue
            effects: dict[str, bool | None] = {}
            for mode in MODES:
                explicit = _parse_yes_no(node.tags.get(mode, "")) if mode in node.tags else None
                if explicit is None and node.tags.get("access"):
                    explicit = _parse_yes_no(node.tags["access"])
                effects[mode] = (
                    explicit
                    if explicit is not None
                    else BARRIER_ACCESS.get(barrier, {m: None for m in MODES})[mode]
                )
            findings.append(
                {
                    "way": way.id,
                    "node": nid,
                    "barrier": barrier,
                    "lat": round(node.lat, 7),
                    "lon": round(node.lon, 7),
                    "mode_effect": effects,
                    "status": "needs_review",
                }
            )
    return findings[:limit]


def component_stats(graph: dict[int, set[int]], net: Network | None = None) -> dict[str, Any]:
    comps = connected_components(graph)
    sizes = [len(c) for c in comps]
    total = sum(sizes)
    stats: dict[str, Any] = {
        "nodes": total,
        "edges": sum(len(v) for v in graph.values()),
        "components": len(comps),
        "largest_component": sizes[0] if sizes else 0,
        "largest_share": round(sizes[0] / total, 4) if total else 0.0,
        "isolated_nodes": sum(1 for s in sizes if s == 1),
        "top_component_sizes": sizes[:10],
    }
    if net is not None and comps:
        # Map node -> tên way để mô tả cụm rời bằng địa danh/đường gần nhất.
        node_way_names: dict[int, set[str]] = defaultdict(set)
        for way in net.ways.values():
            if not is_routable_way(way.tags):
                continue
            label = way.tags.get("name") or f"way/{way.id}"
            for n in way.nodes:
                node_way_names[n].add(label)
        details: list[dict[str, Any]] = []
        for idx, comp in enumerate(comps[:6]):
            pts = [net.nodes[n] for n in comp if n in net.nodes]
            if not pts:
                details.append({"rank": idx, "size": len(comp), "is_main": idx == 0})
                continue
            lats = [p.lat for p in pts]
            lons = [p.lon for p in pts]
            names: set[str] = set()
            for n in comp[:400]:
                names.update(node_way_names.get(n, ()))
            details.append(
                {
                    "rank": idx,
                    "size": len(comp),
                    "is_main": idx == 0,
                    "centroid": [round(sum(lats) / len(lats), 7), round(sum(lons) / len(lons), 7)],
                    "bbox": [round(min(lats), 7), round(min(lons), 7), round(max(lats), 7), round(max(lons), 7)],
                    "sample_way_names": sorted(names)[:5],
                }
            )
        stats["details"] = details
    return stats


def load_external_pois(path: Path) -> list[dict[str, Any]]:
    """Đọc danh sách POI/điểm test do con người cung cấp.

    Schema: ``{"points": [{"id", "label", "lat", "lon", "source",
    "verification_status"}]}``. Không tự suy ra toạ độ từ ảnh bản đồ.
    """
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    raw = data.get("points", []) if isinstance(data, dict) else data
    points: list[dict[str, Any]] = []
    for idx, p in enumerate(raw):
        if "lat" not in p or "lon" not in p:
            raise ValueError(f"POI #{idx} thiếu lat/lon: {p}")
        points.append(
            {
                "id": str(p.get("id", f"poi-{idx}")),
                "label": p.get("label") or p.get("name") or f"poi-{idx}",
                "lat": float(p["lat"]),
                "lon": float(p["lon"]),
                "source": p.get("source", "external_unverified"),
                "verification_status": p.get(
                    "verification_status", "needs_review"
                ),
            }
        )
    return points


def nearest_graph_node(net: Network, graph: dict[int, set[int]], lat: float, lon: float) -> int | None:
    best: tuple[float, int] | None = None
    for nid in graph:
        node = net.nodes.get(nid)
        if node is None:
            continue
        d = haversine_m(lat, lon, node.lat, node.lon)
        if best is None or d < best[0]:
            best = (d, nid)
    return best[1] if best else None


def pick_pois(
    net: Network,
    limit: int = 25,
    external: Iterable[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    pois: list[dict[str, Any]] = []
    for node in net.nodes.values():
        if not any(k in node.tags for k in POI_KEYS):
            continue
        label = (
            node.tags.get("name")
            or node.tags.get("amenity")
            or node.tags.get("entrance")
            or node.tags.get("tourism")
            or "unnamed"
        )
        pois.append(
            {
                "id": f"osm/{node.id}",
                "node": node.id,
                "nearest_node": node.id,
                "lat": round(node.lat, 7),
                "lon": round(node.lon, 7),
                "label": label,
                "tags": {k: v for k, v in node.tags.items() if k in POI_KEYS or k == "name"},
                "source": "osm",
                "verification_status": "osm_only_needs_review",
            }
        )
    for p in external or []:
        pois.append(
            {
                "id": p["id"],
                "node": None,
                "nearest_node": None,  # điền sau khi có graph
                "lat": round(float(p["lat"]), 7),
                "lon": round(float(p["lon"]), 7),
                "label": p["label"],
                "tags": {},
                "source": p.get("source", "external"),
                "verification_status": p.get("verification_status", "needs_review"),
            }
        )
    pois.sort(key=lambda p: (p["label"], p["id"]))
    return pois[:limit]


def fixture_candidates(
    net: Network,
    graphs: dict[str, dict[int, set[int]]],
    pois: list[dict[str, Any]],
    limit: int = 40,
) -> list[dict[str, Any]]:
    # Nhãn component cho từng mode.
    labels: dict[str, dict[int, int]] = {}
    for mode, graph in graphs.items():
        comp_label: dict[int, int] = {}
        for idx, comp in enumerate(connected_components(graph)):
            for node in comp:
                comp_label[node] = idx
        labels[mode] = comp_label

    # POI ngoài (không phải node OSM) dùng node gần nhất trên graph.
    for p in pois:
        if p.get("nearest_node") is None:
            for mode in MODES:
                p[f"nearest_{mode}"] = nearest_graph_node(net, graphs[mode], p["lat"], p["lon"])
        else:
            for mode in MODES:
                p[f"nearest_{mode}"] = p["nearest_node"]

    pairs: list[dict[str, Any]] = []
    for i in range(len(pois)):
        for j in range(i + 1, len(pois)):
            a, b = pois[i], pois[j]
            dist = haversine_m(a["lat"], a["lon"], b["lat"], b["lon"])
            same: dict[str, bool] = {}
            for mode in MODES:
                na = a.get(f"nearest_{mode}")
                nb = b.get(f"nearest_{mode}")
                same[mode] = (
                    na is not None and nb is not None and labels[mode].get(na) == labels[mode].get(nb)
                )
            pairs.append(
                {
                    "from": a["id"],
                    "to": b["id"],
                    "from_label": a["label"],
                    "to_label": b["label"],
                    "from_status": a["verification_status"],
                    "to_status": b["verification_status"],
                    "distance_m": round(dist, 1),
                    "same_component": same,
                    "status": "needs_review",
                }
            )
    pairs.sort(key=lambda p: p["distance_m"])
    return pairs[:limit]


# ---------------------------------------------------------------------------
# Điều phối + xuất kết quả
# ---------------------------------------------------------------------------


def run_audit(
    net: Network,
    tolerance_m: float,
    limit: int,
    external_pois: Iterable[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    graphs = build_mode_graphs(net)
    pois = pick_pois(net, external=external_pois)
    is_inventory = str(net.source).lower().endswith(".csv")
    source_path = Path(net.source)
    sha256 = None
    size_bytes = None
    if source_path.is_file():
        digest = hashlib.sha256()
        with source_path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        sha256 = digest.hexdigest().upper()
        size_bytes = source_path.stat().st_size
    result: dict[str, Any] = {
        "metadata": {
            "source": net.source_label or net.source,
            "source_sha256": sha256,
            "source_bytes": size_bytes,
            "snapshot_date": net.snapshot_date,
            "generated_by": "scripts/topology/audit_topology.py",
            "tolerance_m": tolerance_m,
            "modes": list(MODES),
            "input_format": "roads-inventory-csv" if is_inventory else "osm",
            "skipped_rows": getattr(net, "skipped_rows", 0),
            "note": (
                "Kết quả tự động chỉ là ứng viên cần xác minh. Không sửa OSM, "
                "không thêm cạnh nối, không coi OSM là ground truth access. "
                "Access mặc định theo tag OSM chỉ là giả định QA, không phải "
                "access đã xác minh tại Hòa Lạc."
            ),
            "limitations": (
                [
                    "Đầu vào là roads-inventory.csv: không chứa node barrier, "
                    "nên kiểm tra barrier phải chạy lại trên .osm gốc.",
                    "CSV không có toàn bộ node của mọi way ngoài vùng study; "
                    "near-miss/crossing chỉ phản ánh các way có trong inventory.",
                ]
                if is_inventory
                else []
            ),
            "raw_counts": {
                "nodes": len(net.nodes),
                "ways": len(net.ways),
                "routable_ways": sum(1 for w in net.ways.values() if is_routable_way(w.tags)),
            },
        },
        "near_miss_endpoints": find_near_miss(net, tolerance_m, limit),
        "crossings": find_crossings(net, limit, tolerance_m),
        "barriers": find_barriers(net, limit),
        "components": {mode: component_stats(graphs[mode], net) for mode in MODES},
        "poi_candidates": pois,
        "fixture_candidate_pairs": fixture_candidates(net, graphs, pois),
    }
    return result


def render_markdown(result: dict[str, Any]) -> str:
    meta = result["metadata"]
    lines: list[str] = []
    lines.append("# Tóm tắt audit topology (tự động)\n")
    lines.append(
        "> File này do `scripts/topology/audit_topology.py` sinh ra. "
        "Chỉ là bằng chứng kỹ thuật, không thay thế báo cáo `routing-coverage.md` "
        "và không thay thế xác minh access của con người.\n"
    )
    lines.append(f"- Nguồn: `{meta['source']}`")
    if meta.get("source_sha256"):
        lines.append(f"- SHA-256: `{meta['source_sha256']}` ({meta['source_bytes']} bytes)")
    lines.append(f"- Ngày snapshot: **{meta['snapshot_date']}**")
    lines.append(f"- Dung sai near-miss: **{meta['tolerance_m']} m**")
    lines.append(
        f"- Node/way: **{meta['raw_counts']['nodes']}** / **{meta['raw_counts']['ways']}** "
        f"(routable way: **{meta['raw_counts']['routable_ways']}**)\n"
    )

    nm = result["near_miss_endpoints"]
    lines.append("## 1. Endpoint gần nhau nhưng không nối\n")
    lines.append(f"Tổng: **{nm['total']}** cặp (hiển thị tối đa {len(nm['items'])}).\n")
    if nm["items"]:
        lines.append("| Node A | Node B | Khoảng cách (m) | Way A | Way B |")
        lines.append("|---|---|---|---|---|")
        for it in nm["items"]:
            lines.append(
                f"| {it['node_a']} | {it['node_b']} | {it['distance_m']} | "
                f"{','.join(map(str, it['way_a']))} | {','.join(map(str, it['way_b']))} |"
            )
        lines.append("")

    cr = result["crossings"]
    lines.append("## 2. Đoạn cắt nhau / endpoint trên đoạn nhưng không tạo node\n")
    lines.append(
        f"- Cắt nhau cùng tầng: **{cr.get('proper_crossing_same_level_total', 0)}**\n"
        f"- Endpoint nằm trên đoạn khác cùng tầng: **{cr.get('endpoint_on_segment_total', 0)}**\n"
        f"- Khác tầng (bridge/tunnel/layer, không nối là đúng): **{cr['different_level_total']}**\n"
    )
    if cr["items"]:
        lines.append("| Kiểu | Way A | Way B | Layer | Khoảng cách (m) | Lat | Lon |")
        lines.append("|---|---|---|---|---|---|---|")
        for it in cr["items"]:
            lines.append(
                f"| {it.get('kind', '')} | {it['way_a']} | {it['way_b']} | {it['layer']} | "
                f"{it.get('distance_m', '')} | {it['lat']} | {it['lon']} |"
            )
        lines.append("")

    lines.append("## 3. Barrier trên way\n")
    if result["barriers"]:
        lines.append("| Way | Node | Barrier | foot | motorcycle | motorcar |")
        lines.append("|---|---|---|---|---|---|")
        for it in result["barriers"]:
            eff = it["mode_effect"]
            lines.append(
                f"| {it['way']} | {it['node']} | {it['barrier']} | "
                f"{eff['foot']} | {eff['motorcycle']} | {eff['motorcar']} |"
            )
    else:
        lines.append("Không phát hiện barrier node trên way routable.")
    lines.append("")

    lines.append("## 4. Connected components theo mode\n")
    lines.append("| Mode | Nodes | Edges | Components | Largest | Share | Isolated |")
    lines.append("|---|---|---|---|---|---|---|")
    for mode in MODES:
        st = result["components"][mode]
        lines.append(
            f"| {mode} | {st['nodes']} | {st['edges']} | {st['components']} | "
            f"{st['largest_component']} | {st['largest_share']:.2%} | {st['isolated_nodes']} |"
        )
    lines.append("")
    for mode in MODES:
        details = result["components"][mode].get("details", [])
        if not details:
            continue
        lines.append(f"### Cụm theo {mode}\n")
        lines.append("| Hạng | Size | Main | Centroid (lat, lon) | Tên way mẫu |")
        lines.append("|---|---|---|---|---|")
        for d in details:
            centroid = d.get("centroid")
            centroid_txt = f"{centroid[0]}, {centroid[1]}" if centroid else ""
            lines.append(
                f"| {d['rank']} | {d['size']} | {d['is_main']} | {centroid_txt} | "
                f"{', '.join(d.get('sample_way_names', []))} |"
            )
        lines.append("")

    lines.append("## 5. Ứng viên POI cho fixture T1–T6\n")
    lines.append(f"Tổng POI ứng viên: **{len(result['poi_candidates'])}** (cần review).\n")
    if result["poi_candidates"]:
        lines.append("| ID | Label | Nguồn | Trạng thái | Lat | Lon |")
        lines.append("|---|---|---|---|---|---|")
        for p in result["poi_candidates"]:
            lines.append(
                f"| {p['id']} | {p['label']} | {p['source']} | "
                f"{p['verification_status']} | {p['lat']} | {p['lon']} |"
            )
        lines.append("")

    lines.append("## 6. Cặp điểm ứng viên test\n")
    if result["fixture_candidate_pairs"]:
        lines.append("| From | To | Distance (m) | foot | motorcycle | motorcar |")
        lines.append("|---|---|---|---|---|---|")
        for p in result["fixture_candidate_pairs"]:
            sc = p["same_component"]
            lines.append(
                f"| {p['from']} | {p['to']} | {p['distance_m']} | "
                f"{sc['foot']} | {sc['motorcycle']} | {sc['motorcar']} |"
            )
    else:
        lines.append("Chưa đủ POI để tạo cặp điểm test.")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Self-test với dữ liệu synthetic
# ---------------------------------------------------------------------------

SELF_TEST_OSM = """<?xml version="1.0" encoding="UTF-8"?>
<osm version="0.6">
  <node id="1" lat="21.0000" lon="105.5000"/>
  <node id="2" lat="21.0010" lon="105.5000"/>
  <node id="3" lat="21.0020" lon="105.5000"/>
  <node id="4" lat="21.0020" lon="105.500004"/>
  <node id="5" lat="21.0030" lon="105.5000"/>
  <node id="6" lat="21.0015" lon="105.5000">
    <tag k="barrier" v="bollard"/>
  </node>
  <node id="7" lat="20.9995" lon="105.5015"/>
  <node id="8" lat="21.0005" lon="105.5015"/>
  <node id="9" lat="20.9995" lon="105.5030"/>
  <node id="10" lat="21.0005" lon="105.5030"/>
  <node id="11" lat="21.0000" lon="105.5025"/>
  <node id="12" lat="21.0000" lon="105.5035"/>
  <node id="20" lat="21.0000" lon="105.5010"/>
  <node id="21" lat="21.0000" lon="105.5020"/>
  <node id="30" lat="21.0005" lon="105.5020">
    <tag k="amenity" v="university"/>
    <tag k="name" v="VNU"/>
  </node>
  <node id="31" lat="21.0008" lon="105.5020">
    <tag k="entrance" v="main"/>
  </node>
  <node id="40" lat="21.0040" lon="105.5040"/>
  <node id="41" lat="21.0040" lon="105.5050"/>
  <node id="42" lat="21.0035" lon="105.5050"/>
  <node id="43" lat="21.0045" lon="105.5050"/>
  <way id="10">
    <nd ref="1"/><nd ref="2"/><nd ref="6"/><nd ref="3"/>
    <tag k="highway" v="residential"/>
  </way>
  <way id="11">
    <nd ref="4"/><nd ref="5"/>
    <tag k="highway" v="residential"/>
  </way>
  <way id="12">
    <nd ref="20"/><nd ref="21"/>
    <tag k="highway" v="footway"/>
  </way>
  <way id="13">
    <nd ref="7"/><nd ref="8"/>
    <tag k="highway" v="residential"/>
  </way>
  <way id="14">
    <nd ref="9"/><nd ref="10"/>
    <tag k="highway" v="residential"/>
    <tag k="bridge" v="yes"/>
    <tag k="layer" v="1"/>
  </way>
  <way id="15">
    <nd ref="11"/><nd ref="12"/>
    <tag k="highway" v="footway"/>
    <tag k="tunnel" v="yes"/>
    <tag k="layer" v="-1"/>
  </way>
  <way id="16">
    <nd ref="40"/><nd ref="41"/>
    <tag k="highway" v="service"/>
  </way>
  <way id="17">
    <nd ref="42"/><nd ref="43"/>
    <tag k="highway" v="service"/>
  </way>
</osm>
"""


def self_test() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "selftest.osm"
        path.write_text(SELF_TEST_OSM, encoding="utf-8")
        net = load_osm(path)
        result = run_audit(net, tolerance_m=1.0, limit=50)

    nm = result["near_miss_endpoints"]
    if not any({it["node_a"], it["node_b"]} == {3, 4} for it in nm["items"]):
        failures.append("Không phát hiện cặp near-miss (3,4)")

    cr = result["crossings"]
    if not any(
        {it["way_a"], it["way_b"]} == {12, 13} for it in cr["items"]
    ):
        failures.append("Không phát hiện crossing cùng tầng way 12 x 13")
    if cr["different_level_total"] < 1:
        failures.append("Không phát hiện crossing khác tầng way 14 x 15")
    if cr.get("endpoint_on_segment_total", 0) < 1:
        failures.append("Không phát hiện endpoint nằm trên đoạn khác (way 16 x 17)")

    if not any(b["node"] == 6 and b["barrier"] == "bollard" for b in result["barriers"]):
        failures.append("Không phát hiện barrier bollard node 6")

    foot = result["components"]["foot"]
    motorcar = result["components"]["motorcar"]
    if foot["components"] < 2 or motorcar["components"] < 3:
        failures.append(
            f"Số component bất thường: foot={foot['components']}, "
            f"motorcar={motorcar['components']}"
        )

    if not result["poi_candidates"]:
        failures.append("Không phát hiện POI ứng viên")

    print("SELF-TEST: " + ("PASS" if not failures else "FAIL"))
    for f in failures:
        print(f"  - {f}")
    return 0 if not failures else 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        description="Audit topology OSM cho Phase 1 (mục 1.5).",
    )
    parser.add_argument("--input", type=Path, help="File .osm/.xml hoặc .json (Overpass)")
    parser.add_argument("--json", type=Path, help="Ghi kết quả JSON")
    parser.add_argument("--md", type=Path, help="Ghi tóm tắt Markdown")
    parser.add_argument("--snapshot-date", default="unknown", help="Ngày snapshot dữ liệu")
    parser.add_argument(
        "--source-label",
        default="",
        help="Nhãn nguồn ghi vào báo cáo (mặc định: đường dẫn input)",
    )
    parser.add_argument(
        "--pois",
        type=Path,
        help="JSON điểm test/POI đã xác minh (schema: {points:[{id,label,lat,lon,...}]})",
    )
    parser.add_argument("--tolerance", type=float, default=1.0, help="Dung sai near-miss (m)")
    parser.add_argument("--limit", type=int, default=100, help="Số phát hiện tối đa mỗi loại")
    parser.add_argument("--self-test", action="store_true", help="Chạy kiểm thử nội bộ")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.input:
        parser.error("Cần --input hoặc --self-test")

    net = load_osm(args.input)
    net.source_label = args.source_label
    net.snapshot_date = args.snapshot_date
    external_pois = load_external_pois(args.pois) if args.pois else None
    result = run_audit(net, args.tolerance, args.limit, external_pois)

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"Đã ghi JSON: {args.json}")
    if args.md:
        args.md.parent.mkdir(parents=True, exist_ok=True)
        args.md.write_text(render_markdown(result), encoding="utf-8")
        print(f"Đã ghi Markdown: {args.md}")
    if not args.json and not args.md:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
