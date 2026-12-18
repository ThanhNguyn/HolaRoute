#!/usr/bin/env python3
"""Extract a read-only barrier inventory from the real Hoa Lac PBF extract.

No access conclusion is inferred: every barrier keeps access_status=unknown.
No file other than the requested derived reports is modified.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import osmium
from pyproj import Transformer
from shapely.geometry import LineString, Point, shape
from shapely.ops import transform as shp_transform
from shapely.ops import nearest_points

ROOT = Path(__file__).resolve().parents[1]
PBF = ROOT / "data/processed/osm/hoa-lac-bbox-extract.osm.pbf"
STUDY = ROOT / "data/boundary/hoa-lac-study-area.geojson"
OUT_CSV = ROOT / "data/derived/barriers-inventory.csv"
OUT_MD = ROOT / "docs/reports/barrier-inventory.md"
TOL_NEAR = 10.0
TOL_PARALLEL = 3.0
ANGLE_PARALLEL = 35.0
TRANSFORMER = Transformer.from_crs(4326, 32648, always_xy=True)


class Loader(osmium.SimpleHandler):
    def __init__(self) -> None:
        super().__init__()
        self.nodes: dict[int, tuple[float, float]] = {}
        self.tags: dict[int, dict[str, str]] = {}
        self.ways: dict[int, tuple[list[int], dict[str, str]]] = {}
        self.way_meta: dict[int, tuple[int, str]] = {}
        self.node_meta: dict[int, tuple[int, str]] = {}
        self.rel_tags: list[tuple[int, dict[str, str]]] = []

    def node(self, n) -> None:  # noqa: ANN001
        self.nodes[n.id] = (n.location.lon, n.location.lat)
        self.tags[n.id] = dict(n.tags)
        self.node_meta[n.id] = (n.version, n.timestamp.isoformat().replace("+00:00", "Z"))

    def way(self, w) -> None:  # noqa: ANN001
        self.ways[w.id] = ([x.ref for x in w.nodes], dict(w.tags))
        self.way_meta[w.id] = (w.version, w.timestamp.isoformat().replace("+00:00", "Z"))

    def relation(self, r) -> None:  # noqa: ANN001
        self.rel_tags.append((r.id, dict(r.tags)))


def angle_deg(a: tuple[float, float], b: tuple[float, float]) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx == 0 and dy == 0:
        return 0.0
    return math.degrees(math.atan2(dy, dx)) % 180.0


def min_angle(a: float, b: float) -> float:
    d = abs(a - b) % 180.0
    return min(d, 180.0 - d)


def angle_at(pts: list[tuple[float, float]], p: Point) -> float:
    """Orientation of the segment nearest to p."""
    best = (float("inf"), 0.0)
    for a, b in zip(pts, pts[1:]):
        seg = LineString([a, b])
        d = seg.distance(p)
        if d < best[0]:
            best = (d, angle_deg(a, b))
    return best[1]


def pair_relation(b_line: LineString, b_pts, b_ns: list[int],
                  h_line: LineString, h_pts, h_ns: list[int]) -> dict | None:
    dist = b_line.distance(h_line)
    if dist > TOL_NEAR:
        return None
    shared = len(set(b_ns) & set(h_ns))
    inter = b_line.intersection(h_line)
    intersects = not inter.is_empty
    if intersects:
        if inter.geom_type == "Point":
            ref = inter
        elif inter.geom_type == "MultiPoint":
            ref = list(inter.geoms)[0]
        else:
            ref = inter.centroid
    else:
        ref = nearest_points(b_line, h_line)[0]

    ang = min_angle(angle_at(b_pts, ref), angle_at(h_pts, ref))
    proper_crossing = False
    endpoint_touch = False
    if intersects and ang >= ANGLE_PARALLEL:
        # Crossing needs the barrier to pass through the highway line
        # (intersection interior to barrier), not merely end on it.
        pts = [inter] if inter.geom_type == "Point" else list(getattr(inter, "geoms", [inter]))
        for pt in pts:
            if pt.geom_type != "Point":
                pt = pt.centroid
            interior_b = all(pt.distance(Point(x)) > 1e-6 for x in (b_pts[0], b_pts[-1]))
            if interior_b:
                proper_crossing = True
            else:
                endpoint_touch = True
    return {
        "distance_m": round(float(dist), 2),
        "angle_deg": round(float(ang), 1),
        "shared_nodes": shared,
        "intersects": intersects,
        "proper_crossing": proper_crossing,
        "endpoint_touch": endpoint_touch,
        "parallel": ang < ANGLE_PARALLEL,
    }


def tags_json(tags: dict[str, str]) -> str:
    return json.dumps(dict(sorted(tags.items())), ensure_ascii=False, separators=(",", ":"))


def potential_impact(barrier: str, relation: str, crossed_classes: set[str]) -> tuple[str, str, str]:
    """Qualitative physical-impact cue only. Never a legal access conclusion."""
    if barrier == "gate":
        return (
            "may_block_if_closed_or_locked_unverified",
            "may_block_if_closed_or_locked_unverified",
            "may_block_if_closed_or_locked_unverified",
        )
    if barrier == "lift_gate":
        return (
            "may_pass_if_bypass_or_raised;may_block_if_down_unverified",
            "may_block_if_down_unverified",
            "may_block_if_down_unverified",
        )
    if barrier == "bollard":
        return (
            "may_pass_if_gap_unverified",
            "may_block_if_spacing_too_narrow_unverified",
            "may_block_if_spacing_too_narrow_unverified",
        )
    if barrier == "block":
        return (
            "may_block_if_road_obstructed_unverified",
            "may_block_if_road_obstructed_unverified",
            "may_block_if_road_obstructed_unverified",
        )
    if barrier == "kerb":
        carriageway = {"tertiary", "tertiary_link", "residential", "service", "unclassified",
                       "track", "trunk", "trunk_link", "primary", "secondary"}
        if relation == "crossing" and crossed_classes & carriageway:
            return (
                "kerb_at_carriageway_crossing;height_or_ramp_unverified",
                "kerb_line_crosses_carriageway_geometry;may_affect_crossing_unverified",
                "kerb_line_crosses_carriageway_geometry;may_affect_crossing_unverified",
            )
        if relation == "crossing" and crossed_classes & {"construction", "proposed"}:
            return (
                "kerb_crosses_planned_or_construction_way_geometry;unverified",
                "kerb_crosses_planned_or_construction_way_geometry;unverified",
                "kerb_crosses_planned_or_construction_way_geometry;unverified",
            )
        if relation == "crossing":
            return (
                "kerb_at_footway_sidewalk_or_crossing;height_or_ramp_unverified",
                "kerb_on_footway_crossing_geometry;not_directly_carriageway;unverified",
                "kerb_on_footway_crossing_geometry;not_directly_carriageway;unverified",
            )
        return (
            "low_impact_if_travel_parallel;height_affects_crossing_unverified",
            "low_impact_if_travel_parallel_unverified",
            "low_impact_if_travel_parallel_unverified",
        )
    if barrier == "fence":
        if relation == "crossing":
            return (
                "may_block_foot_if_fence_line_crossed_unverified",
                "may_block_motorcycle_if_fence_line_crossed_unverified",
                "may_block_motorcar_if_fence_line_crossed_unverified",
            )
        return (
            "may_be_boundary_along_way;impact_if_parallel_low_unverified",
            "may_be_boundary_along_way;impact_if_parallel_low_unverified",
            "may_be_boundary_along_way;impact_if_parallel_low_unverified",
        )
    if barrier == "wall":
        return (
            "possible_boundary_wall;may_block_if_crossed_unverified",
            "possible_boundary_wall;may_block_if_crossed_unverified",
            "possible_boundary_wall;may_block_if_crossed_unverified",
        )
    return ("unknown_unverified", "unknown_unverified", "unknown_unverified")


def main() -> int:
    loader = Loader()
    loader.apply_file(str(PBF))
    missing_refs = 0
    for ns, _ in loader.ways.values():
        for n in ns:
            if n not in loader.nodes:
                missing_refs += 1
    if missing_refs:
        print(f"ERROR: {missing_refs} missing way node refs", file=sys.stderr)
        return 1

    study_wgs = shape(json.loads(STUDY.read_text(encoding="utf-8"))["features"][0]["geometry"])
    study_proj = shp_transform(lambda x, y, z=None: TRANSFORMER.transform(x, y), study_wgs)

    highway = {
        wid: (ns, tags)
        for wid, (ns, tags) in loader.ways.items()
        if "highway" in tags
    }
    n2w: dict[int, list[int]] = defaultdict(list)
    for wid, (ns, _) in loader.ways.items():
        for n in ns:
            n2w[n].append(wid)

    hw_pts = {
        wid: [TRANSFORMER.transform(*loader.nodes[n]) for n in ns]
        for wid, (ns, _) in highway.items()
    }
    hw_lines = {wid: LineString(pts) for wid, pts in hw_pts.items()}
    hw_nodes = {wid: set(ns) for wid, (ns, _) in highway.items()}

    rows: list[dict[str, object]] = []

    # ---- Barrier nodes ----
    for nid, tags in sorted(loader.tags.items()):
        if "barrier" not in tags:
            continue
        lon, lat = loader.nodes[nid]
        p_wgs = Point(lon, lat)
        p_proj = Point(TRANSFORMER.transform(lon, lat))
        containing = sorted(n2w[nid])
        hw_containing = [w for w in containing if w in highway]
        non_hw_containing = [w for w in containing if w not in highway]

        nearest = min(((p_proj.distance(hw_lines[w]), w) for w in highway), default=(None, None))
        if hw_containing:
            relation = "crossing_on_highway"
            details = []
            for w in hw_containing:
                ns, wt = highway[w]
                role = "endpoint" if nid in (ns[0], ns[-1]) else "interior"
                details.append({
                    "osm_way_id": w, "highway": wt.get("highway"), "name": wt.get("name"),
                    "on_way_role": role, "way_vertex_index": ns.index(nid),
                    "raw_way_tags": wt,
                })
            related_hw = hw_containing
            method = "shared_node_vertex_on_highway_way"
            crossed_classes = {highway[w][1].get("highway", "") for w in hw_containing}
        else:
            relation = "not_on_highway"
            details = []
            related_hw = []
            method = "no_highway_way_contains_node"
            crossed_classes = set()

        impact = potential_impact(tags["barrier"], relation, crossed_classes)
        notes = []
        if non_hw_containing:
            notes.append("also_on_non_highway_way:" + ",".join(str(x) for x in non_hw_containing))
            for w in non_hw_containing:
                wt = loader.ways[w][1]
                notes.append(f"way_{w}_tags=" + tags_json(wt))
        if not hw_containing and nearest[1] is not None:
            notes.append(
                f"nearest_highway_way={nearest[1]}:{highway[nearest[1]][1].get('highway')}"
                f":distance_m={nearest[0]:.2f}:not_a_direct_link"
            )
        if tags.get("access"):
            notes.append(f"raw_access_tag={tags['access']} (cue only; not proof)")
        notes.append("access_status remains unknown; no field evidence")

        rows.append({
            "osm_type": "node", "osm_id": nid, "barrier_type": tags["barrier"],
            "raw_tags_json": tags_json(tags), "version": loader.node_meta[nid][0],
            "timestamp_utc": loader.node_meta[nid][1],
            "lon": f"{lon:.7f}", "lat": f"{lat:.7f}", "node_count": "",
            "length_m": "", "in_study_polygon": str(study_wgs.covers(p_wgs)).lower(),
            "containing_way_ids": ",".join(str(x) for x in containing),
            "related_highway_way_ids": ",".join(str(x) for x in related_hw),
            "nearest_highway_way_id": nearest[1] if nearest[1] is not None else "",
            "nearest_highway_distance_m": f"{nearest[0]:.2f}" if nearest[0] is not None else "",
            "spatial_link_method": method,
            "relation_class": relation,
            "crossing_or_longitudinal": "crossing (node trên tuyến)" if relation.startswith("crossing") else "not_linked_to_highway",
            "relation_details_json": json.dumps(details, ensure_ascii=False, separators=(",", ":")),
            "potential_impact_foot": impact[0],
            "potential_impact_motorcycle": impact[1],
            "potential_impact_motorcar": impact[2],
            "access_status": "unknown",
            "verification_status": "osm_tag_spatial_link_unverified",
            "field_verification_priority": "P1",
            "notes": " | ".join(notes),
        })

    # ---- Barrier ways ----
    for wid, (ns, tags) in sorted(loader.ways.items()):
        if "barrier" not in tags:
            continue
        b_pts = [TRANSFORMER.transform(*loader.nodes[n]) for n in ns]
        b_line = LineString(b_pts)
        intersects_ids: list[int] = []
        crossing_ids: list[int] = []
        parallel: list[tuple[float, int]] = []
        touch_ids: list[int] = []
        relation_details: list[dict] = []
        for hwid in sorted(highway):
            rel = pair_relation(b_line, b_pts, ns, hw_lines[hwid], hw_pts[hwid], list(hw_nodes[hwid]))
            if rel is None:
                continue
            if rel["intersects"]:
                intersects_ids.append(hwid)
            if rel["proper_crossing"]:
                crossing_ids.append(hwid)
            if rel["endpoint_touch"]:
                touch_ids.append(hwid)
            if rel["parallel"]:
                parallel.append((rel["distance_m"], hwid))
            if rel["intersects"] or rel["distance_m"] <= TOL_PARALLEL:
                wt = highway[hwid][1]
                relation_details.append({
                    "osm_way_id": hwid, "highway": wt.get("highway"),
                    "footway": wt.get("footway"), "crossing": wt.get("crossing"),
                    "cycleway": wt.get("cycleway"), "name": wt.get("name"),
                    **rel,
                })

        # direct/clear crossing wins; else nearest parallel; else non-linked.
        if crossing_ids:
            relation = "crossing"
            related = sorted(set(crossing_ids) | {w for w in intersects_ids})
            crossed_classes = {highway[w][1].get("highway", "") for w in crossing_ids}
            method = "proper_perpendicular_intersection_with_highway_geometry"
        else:
            parallel.sort()
            related = sorted(set(w for d, w in parallel if d <= TOL_PARALLEL))
            if parallel:
                best_d, best_w = parallel[0]
                if not related and best_d <= TOL_NEAR:
                    related = [best_w]
                relation = "longitudinal" if (related or best_d <= TOL_NEAR) else "not_linked"
                crossed_classes = set()
                method = f"parallel_to_highway_geometry(angle<{ANGLE_PARALLEL:.0f}deg)"
            elif touch_ids:
                relation = "endpoint_touch"
                related = sorted(set(touch_ids))
                crossed_classes = set()
                method = "barrier_endpoint_touches_highway_at_angle"
            elif b_line.distance(min(hw_lines.values(), key=lambda g: b_line.distance(g))) <= TOL_NEAR:
                relation = "near_adjacent_not_crossing"
                related = []
                crossed_classes = set()
                method = "within_10m_of_highway_without_intersection_or_parallel"
            else:
                relation = "not_linked"
                related = []
                crossed_classes = set()
                method = "no_highway_within_10m"

        nearest_d, nearest_w = min(
            ((b_line.distance(hw_lines[w]), w) for w in highway), default=(None, None)
        )
        notes = []
        if relation == "crossing":
            notes.append("crosses_highway_way(s):" + ",".join(str(x) for x in crossing_ids))
        if parallel:
            notes.append(
                "parallel_highway_way(s)<=3m:" + ",".join(
                    str(w) for d, w in parallel if d <= TOL_PARALLEL
                )
            )
        if tags.get("access"):
            notes.append(f"raw_access_tag={tags['access']} (cue only; not proof)")
        notes.append("access_status remains unknown; no field evidence")

        impact = potential_impact(tags["barrier"], relation, crossed_classes)
        if tags["barrier"] in ("fence", "wall") and relation in ("crossing", "near_adjacent_not_crossing"):
            priority = "P1"
        elif relation == "longitudinal" and tags["barrier"] == "kerb":
            priority = "P3"
        elif tags["barrier"] in ("fence", "wall") and relation == "longitudinal":
            priority = "P2"
        else:
            priority = "P2"

        centroid = b_line.centroid
        lon_c, lat_c = TRANSFORMER.transform(centroid.x, centroid.y, direction="INVERSE")
        rows.append({
            "osm_type": "way", "osm_id": wid, "barrier_type": tags["barrier"],
            "raw_tags_json": tags_json(tags), "version": loader.way_meta[wid][0],
            "timestamp_utc": loader.way_meta[wid][1],
            "lon": f"{lon_c:.7f}", "lat": f"{lat_c:.7f}", "node_count": len(ns),
            "length_m": f"{b_line.length:.1f}",
            "in_study_polygon": str(study_proj.intersects(b_line)).lower(),
            "containing_way_ids": "",
            "related_highway_way_ids": ",".join(str(x) for x in related),
            "nearest_highway_way_id": nearest_w if nearest_w is not None else "",
            "nearest_highway_distance_m": f"{nearest_d:.2f}" if nearest_d is not None else "",
            "spatial_link_method": method,
            "relation_class": relation,
            "crossing_or_longitudinal": relation if relation in ("crossing", "longitudinal") else relation,
            "relation_details_json": json.dumps(relation_details, ensure_ascii=False, separators=(",", ":")),
            "potential_impact_foot": impact[0],
            "potential_impact_motorcycle": impact[1],
            "potential_impact_motorcar": impact[2],
            "access_status": "unknown",
            "verification_status": "osm_tag_spatial_link_unverified",
            "field_verification_priority": priority,
            "notes": " | ".join(notes),
        })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys())
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        csv_writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        csv_writer.writeheader()
        csv_writer.writerows(rows)

    # ---- Console summary + markdown report ----
    nodes = [r for r in rows if r["osm_type"] == "node"]
    ways = [r for r in rows if r["osm_type"] == "way"]
    summary = {
        "barrier_nodes": len(nodes),
        "barrier_ways": len(ways),
        "node_types": dict(Counter(r["barrier_type"] for r in nodes)),
        "way_types": dict(Counter(r["barrier_type"] for r in ways)),
        "entrance_elements": sum(
            1 for tags in loader.tags.values() if any(k.startswith("entrance") for k in tags)
        ) + sum(1 for _, tags in loader.ways.values() if any(k.startswith("entrance") for k in tags))
          + sum(1 for _, tags in loader.rel_tags if any(k.startswith("entrance") for k in tags)),
        "in_study_nodes": sum(r["in_study_polygon"] == "true" for r in nodes),
        "in_study_ways": sum(r["in_study_polygon"] == "true" for r in ways),
        "relation_classes": {
            f"{k[0]}:{k[1]}": v
            for k, v in Counter((r["osm_type"], r["relation_class"]) for r in rows).items()
        },
        "access_status": dict(Counter(r["access_status"] for r in rows)),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Wrote {OUT_CSV} ({len(rows)} rows)")

    # ---- Markdown report ----
    import hashlib

    sha = hashlib.sha256(PBF.read_bytes()).hexdigest()

    def esc(x: object) -> str:
        return str(x).replace("|", "\\|").replace("\n", " ")

    def table(headers: list[str], body: list[list[object]]) -> list[str]:
        out = ["| " + " | ".join(headers) + " |",
               "|" + "|".join("---" for _ in headers) + "|"]
        out += ["| " + " | ".join(esc(c) for c in r) + " |" for r in body]
        return out

    md: list[str] = []
    md += [
        "# Barrier inventory — Hòa Lạc (PBF thật)",
        "",
        "> **Trạng thái:** kiểm kê barrier + kiểm tra liên kết không gian; **chưa xác minh thực địa/quyền lưu thông**. "
        "Mọi barrier giữ `access_status=unknown` (fail-closed). Loại barrier chỉ là cue vật lý, **không** dùng để kết luận `allowed`/`prohibited` cho bất kỳ mode nào.",
        "> **Ngày:** 18/12/2026",
        f"> **Nguồn chính:** `data/processed/osm/hoa-lac-bbox-extract.osm.pbf` — SHA-256 `{sha}`; manifest `data/manifests/osm-hoa-lac-bbox-extract.json` "
        "(nguồn `data/raw/vietnam-261214.osm.pbf`, replication timestamp `2026-12-14T21:21:21Z`; bbox `105.4755,20.9885,105.5245,21.0275`; `osmium extract --strategy smart`). "
        "Đây là PBF Hòa Lạc thật, có buffer quanh study polygon.",
        "> **Đối chiếu báo cáo cũ:** `docs/reports/access-rules-review.md` mục 7 dựa trên snapshot XML API ngày 2026-12-13 (bbox không buffer) ghi 11 barrier node / 1.656 barrier way / 0 entrance. "
        "PBF bbox-extract mới hơn có nhiều đối tượng hơn trong vùng buffer; các kết luận access cũ không thay đổi (vẫn `unknown` cho toàn bộ).",
        "> **Phạm vi:** toàn bộ element trong PBF bbox-extract; cột `in_study_polygon` cho biết có giao study polygon `data/boundary/hoa-lac-study-area.geojson` hay không. "
        "15/20 barrier node và 92/1684 barrier way nằm ngoài study polygon nhưng trong bbox buffer.",
        "> **Không sửa** `data/derived/roads-inventory.csv`; không viết topology builder.",
        "",
        "## 1. Tóm tắt kiểm kê",
        "",
        "| Nhóm | Số lượng | Trong study polygon | Loại cụ thể |",
        "|---|---:|---:|---|",
        f"| Barrier node | {len(nodes)} | {sum(r['in_study_polygon']=='true' for r in nodes)} | "
        + ", ".join(f"{k}: {v}" for k, v in sorted(Counter(r['barrier_type'] for r in nodes).items())) + " |",
        f"| Barrier way | {len(ways)} | {sum(r['in_study_polygon']=='true' for r in ways)} | "
        + ", ".join(f"{k}: {v}" for k, v in sorted(Counter(r['barrier_type'] for r in ways).items())) + " |",
        "| Entrance element | 0 | 0 | Không có node/way/relation nào mang key `entrance`/`entrance:*` trong PBF |",
        "| Tổng barrier | 1704 | 1597 | Tất cả `access_status=unknown`, `verification_status=osm_tag_spatial_link_unverified` |",
        "",
        f"- **0 element `entrance=*`** trong PBF bbox-extract; không chứng minh thực địa không có entrance/cổng (snapshot bbox có giới hạn, OSM chưa map đủ).",
        f"- **Tất cả 1.704 barrier** có `access_status=unknown`; 0 barrier được gán allowed/prohibited/conditional.",
        "- **Liên kết không gian:** node được ghép với way khi node là **vertex trực tiếp** của way (`containing_way_ids`); "
        "nếu không nằm trên highway nào thì ghi way chứa node (nếu có) và highway gần nhất kèm khoảng cách, **không** ghép trực tiếp. "
        "Way được chiếu sang UTM 48N (EPSG:32648) để tính khoảng cách/góc: `crossing` khi barrier way cắt ngang geometry highway (góc ≥ 35° và barrier đi xuyên qua, không chỉ chạm đầu); "
        "`longitudinal` khi chạy song song (góc < 35°) trong ≤ 3 m hoặc là đường song song gần nhất ≤ 10 m; "
        "`endpoint_touch` khi chỉ chạm đầu; `near_adjacent_not_crossing` khi ở ≤ 10 m nhưng không cắt/không song song; `not_linked` khi > 10 m.",
        "- **Lưu ý kerb:** có 136 barrier way `crossing` (135 kerb + 1 fence). Trong 135 kerb, các cặp cắt ngang theo loại highway của way bị cắt là `footway` 192 (100 `sidewalk` + 92 `crossing`), `cycleway` 15, `path` 6, `proposed`/`construction` 9, `tertiary` 1 — "
        "không được diễn giải toàn bộ kerb là barie chặn đường. Kerb dọc đường phần lớn là bó vỉa/viền đường.",
        "",
        "### Phân bố quan hệ không gian",
        "",
    ]
    rel_counts = Counter((r["osm_type"], r["barrier_type"], r["relation_class"]) for r in rows)
    rel_body = [[t, b, rel, n] for (t, b, rel), n in sorted(rel_counts.items())]
    md += table(["Loại element", "barrier", "Quan hệ không gian", "Số lượng"], rel_body)
    md += ["", "### Ảnh hưởng tiềm năng (cue vật lý, không phải quyền đi)", "",
           "| Barrier | foot | motorcycle | motorcar | Ghi chú |", "|---|---|---|---|---|",
           "| gate | có thể chặn nếu đóng/khóa | có thể chặn nếu đóng/khóa | có thể chặn nếu đóng/khóa | tag `access=private/no/yes/permissive` chỉ là cue OSM, không phải bằng chứng |",
           "| lift_gate | có thể qua nếu có lối đi bộ/barie mở; có thể chặn nếu hạ | có thể chặn nếu barie hạ | có thể chặn nếu barie hạ | cần kiểm tra trạng thái/giờ mở |",
           "| bollard | có thể qua nếu khe đủ rộng | có thể chặn nếu khoảng cách hẹp | có thể chặn nếu khoảng cách hẹp | chưa có tag khoảng cách |",
           "| block | có thể chặn nếu vật cản ngang đường | có thể chặn | có thể chặn | node `barrier=block` ngoài highway, trên way khuôn viên FPT |",
           "| kerb | thấp nếu đi dọc; có thể ảnh hưởng khi băng qua/cao độ | thấp nếu đi dọc | thấp nếu đi dọc | kerb cắt footway/crossing không phải kerb chặn lòng đường |",
           "| fence | có thể chặn nếu cắt qua | có thể chặn nếu cắt qua | có thể chặn nếu cắt qua | 1 fence cắt 2 way `construction` ngoài study polygon |",
           "| wall | có thể là tường bao; chặn nếu cắt qua | tương tự | tương tự | way tường dài 224,9 m ngoài study polygon |",
           ""]

    # ---- Barrier nodes table ----
    md += ["## 2. Barrier nodes — bảng đầy đủ", ""]
    node_body = []
    for r in nodes:
        det = json.loads(str(r["relation_details_json"]))
        if det:
            ways_txt = "; ".join(
                f"{d['osm_way_id']} ({d['highway']}"
                + (f"/{d['name']}" if d.get("name") else "")
                + f"; {d['on_way_role']})"
                for d in det
            )
            if r["containing_way_ids"] and any(
                str(x) not in {str(d["osm_way_id"]) for d in det}
                for x in str(r["containing_way_ids"]).split(",")
            ):
                ways_txt += "; non-highway containing: " + ",".join(
                    str(x) for x in str(r["containing_way_ids"]).split(",")
                    if str(x) not in {str(d["osm_way_id"]) for d in det}
                )
        else:
            ways_txt = "không nằm trên highway"
            if r["containing_way_ids"]:
                ways_txt += f"; chứa bởi way {r['containing_way_ids']}"
            ways_txt += f"; highway gần nhất {r['nearest_highway_way_id']} ({r['nearest_highway_distance_m']} m, chưa ghép)"
        node_body.append([
            r["osm_id"], r["barrier_type"], r["raw_tags_json"],
            f"{r['lat']}, {r['lon']}", r["in_study_polygon"], ways_txt,
            r["crossing_or_longitudinal"],
            f"F: {r['potential_impact_foot']}; MC: {r['potential_impact_motorcycle']}; CAR: {r['potential_impact_motorcar']}",
            f"{r['verification_status']}; access={r['access_status']}; {r['field_verification_priority']}",
        ])
    md += table(["OSM ID", "Loại barrier", "Raw tags", "Lat, Lon", "Trong study", "Way liên quan (OSM ID, vai trò)", "Cắt ngang/dọc", "Ảnh hưởng tiềm năng F / MC / CAR", "Trạng thái xác minh"], node_body)
    md += [""]

    # ---- Non-kerb barrier ways ----
    md += ["## 3. Barrier ways khác kerb — bảng đầy đủ", ""]
    nonkerb = [r for r in ways if r["barrier_type"] != "kerb"]
    nk_body = []
    for r in nonkerb:
        nk_body.append([
            r["osm_id"], r["barrier_type"], r["raw_tags_json"], r["length_m"],
            r["in_study_polygon"], r["related_highway_way_ids"] or "(không)",
            r["relation_class"], f"{r['nearest_highway_way_id']} ({r['nearest_highway_distance_m']} m)",
            f"F: {r['potential_impact_foot']}; MC: {r['potential_impact_motorcycle']}; CAR: {r['potential_impact_motorcar']}",
            f"{r['verification_status']}; access={r['access_status']}; {r['field_verification_priority']}",
        ])
    md += table(["OSM ID", "Loại", "Raw tags", "Dài (m)", "Trong study", "Highway way liên quan", "Cắt ngang/dọc", "Highway gần nhất", "Ảnh hưởng tiềm năng F / MC / CAR", "Trạng thái xác minh"], nk_body)
    md += [
        "",
        "- `1569626119` (`barrier=fence`) cắt ngang 2 way `highway=construction` `1213862157`, `1213862160` (đều ngoài study polygon, lifecycle `under_construction`). "
        "Vì vậy fence này không nằm trên đường hiện trạng; vẫn cần xác minh nếu buffer được đưa vào phạm vi.",
        "- `1569626118`, `1569626123` chạy dọc way `construction`/`unclassified`; `1569626124` cách `unclassified` 3,14 m nhưng không cắt/không song song; `1328161773` (`wall`, 224,9 m) chạy dọc gần đường `service`/`residential` ngoài study polygon.",
        ""]

    # ---- Kerb summary ----
    kerbs = [r for r in ways if r["barrier_type"] == "kerb"]
    md += ["## 4. Kerb ways — tổng hợp và bảng đầy đủ", ""]
    kerb_rel = Counter(r["relation_class"] for r in kerbs)
    kerb_extra = [r for r in kerbs if json.loads(str(r["raw_tags_json"])) != {"barrier": "kerb"}]
    cross_by_class: dict[str, list[str]] = defaultdict(list)
    special_cross: list[tuple[str, str]] = []
    for r in kerbs:
        if r["relation_class"] != "crossing":
            continue
        det = json.loads(str(r["relation_details_json"]))
        classes = set()
        for d in det:
            if d["proper_crossing"]:
                classes.add(str(d["highway"]))
                if d["highway"] not in ("footway", "cycleway", "path"):
                    special_cross.append((str(r["osm_id"]), f"{d['osm_way_id']}:{d['highway']}" + (f"/{d.get('name')}" if d.get("name") else "")))
        for c in sorted(classes):
            cross_by_class[c].append(str(r["osm_id"]))
    md += [
        f"- Tổng kerb: **{len(kerbs)}** (study polygon: **{sum(r['in_study_polygon']=='true' for r in kerbs)}**); "
        + ", ".join(f"`{k}`: {v}" for k, v in sorted(kerb_rel.items())) + ".",
        f"- Kerb có tag ngoài `barrier=kerb`: {len(kerb_extra)} way (xem danh sách dưới).",
        "- Phân loại cắt ngang theo `highway` của way bị cắt: "
        + "; ".join(f"`{k}`: {len(v)}" for k, v in sorted(cross_by_class.items())) + ".",
        "- Kerb cắt way không phải footway/cycleway/path: "
        + ", ".join(f"kerb `{a}` cắt `{b}`" for a, b in special_cross) + ".",
        "- Kerb có tag bổ sung (cần xác minh nếu ảnh hưởng thực địa): "
        + ", ".join(f"`{r['osm_id']}` {r['raw_tags_json']}" for r in kerb_extra) + ".",
        "",
        "### 4.1 Bảng kerb đầy đủ (1.679 way)",
        "",
    ]
    kerb_body = []
    for r in kerbs:
        kerb_body.append([
            r["osm_id"], r["raw_tags_json"], r["related_highway_way_ids"] or "(không)",
            r["relation_class"],
            f"{r['nearest_highway_way_id']} ({r['nearest_highway_distance_m']} m)",
            r["in_study_polygon"], r["length_m"],
            f"{r['potential_impact_foot']}; {r['potential_impact_motorcycle']}; {r['potential_impact_motorcar']}",
            f"{r['verification_status']}; access={r['access_status']}; {r['field_verification_priority']}",
        ])
    md += table(["OSM ID", "Raw tags", "Highway way liên quan", "Cắt ngang/dọc", "Highway gần nhất (khoảng cách)", "Trong study", "Dài (m)", "Ảnh hưởng tiềm năng F / MC / CAR", "Trạng thái xác minh"], kerb_body)
    md += ["", "Bản CSV đầy đủ (kèm `relation_details_json`, version, timestamp, tọa độ centroid): [`data/derived/barriers-inventory.csv`](../../data/derived/barriers-inventory.csv).", ""]

    # ---- Field verification ----
    md += ["## 5. Danh sách trường hợp cần xác minh thực địa", "",
           "Thứ tự ưu tiên: **P1** = có thể chặn tuyến/điểm kiểm soát; **P2** = hình học cắt ngang/không rõ liên kết hoặc fence/wall; **P3** = kerb dọc đường (kiểm tra khi có điều kiện). "
           "Mọi mục dưới đây vẫn `unknown`, chưa phải kết luận cấm/cho phép.", ""]
    md += ["### P1 — Barrier nodes (20)", ""]
    for r in sorted(nodes, key=lambda x: (x["barrier_type"], str(x["osm_id"]))):
        r_det = json.loads(str(r["relation_details_json"]))
        rel_txt = ",".join(str(d["osm_way_id"]) for d in r_det) if r_det else f"không có highway; chứa bởi {r['containing_way_ids'] or 'không'}; gần {r['nearest_highway_way_id']} ({r['nearest_highway_distance_m']} m)"
        md.append(
            f"- `{r['osm_id']}` — `{r['barrier_type']}`, tags `{r['raw_tags_json']}`, "
            f"{'trong study' if r['in_study_polygon']=='true' else 'ngoài study (buffer)'}, way {rel_txt}: "
            "xác minh đang mở/đóng, giờ, chiều rộng khe/cổng, kiểm soát ra vào, mode thực tế được qua, có biển báo/nội quy không."
        )
    md += ["", "Nhóm đáng chú ý:", 
           "- Cụm 4 `lift_gate` `14292026833`–`14292026836` trên `tertiary` **Đường Số 3** (`1569001133`, `1569001131`, `1569001132`, `1569001134`) — các way này còn có tag `motorcycle=no`/`motorcar=no`, `oneway=yes` (chỉ là cue OSM, cần xác minh thực địa/ranh giới).",
           "- `14305522164`, `14305522165` (`gate`, `access=no`) trên `service` ngoài study; `14305533006` (`gate`, `access=permissive`) trong study; `13430306192`, `13430306193`, `14302097252` (`gate`, `access=private`) — tag `access` chưa chứng minh quyền đi.",
           "- `10678143848` (`block`) nằm trên way khuôn viên **Trường Đại học FPT** (`800878327`, `amenity=university`), không phải highway; `10678143892` (`gate`) nằm trên cả way FPT `800878327` và endpoint của `track` `1452597892`; `10688428200` (`gate`) nằm trên way **Tiểu đoàn 334** (`landuse=military`), không phải highway; cần xác minh đây là cổng khuôn viên hay barrier trên đường tiếp cận.",
           "- `9840864491` (`lift_gate`) trên **Đường Số 11** (`residential`, ngoài study buffer); `9844633821` trên `service` surface=dirt ngoài study; `12777639278` (`bollard`) trên `residential` **Đường vào Trung tâm Giáo dục Quốc phòng** (trong study).",
           "- 15/20 node nằm ngoài study polygon (trong bbox buffer): nếu buffer không thuộc phạm vi sản phẩm cuối, cần chốt phạm vi trước khi đưa vào kiểm kê chính thức.", ""]
    md += ["### P1/P2 — Barrier ways khác kerb (5)", ""]
    for r in nonkerb:
        md.append(
            f"- `{r['osm_id']}` — `barrier={r['barrier_type']}` {r['length_m']} m, ngoài study polygon, "
            f"{r['relation_class']} với highway `{r['related_highway_way_ids'] or '(không)'}` "
            f"(gần nhất `{r['nearest_highway_way_id']}` {r['nearest_highway_distance_m']} m): xác minh fence/wall có cắt đường thực tế không, có cổng/lối qua không, "
            "và có thuộc phạm vi study/buffer không."
        )
    md += ["", "### P2 — Kerb cắt ngang (136 way)", ""]
    for cls, ids in sorted(cross_by_class.items()):
        md.append(f"- Cắt `highway={cls}` ({len(ids)} kerb): " + ", ".join(f"`{x}`" for x in sorted(ids)))
    md.append("- Đặc biệt kiểm tra thực địa: kerb `1569957724` cắt `tertiary` way `595787153` (Tuyến Số 1); các kerb cắt `proposed`/`construction` (way `1193924635` Tuyến số 04, `1213862160`); kerb cắt `cycleway`/`path`; kerb tại `footway=crossing` xem chiều cao/lowered curb, có gây chặn xe máy/ô tô hay không.")
    md += ["", "### P2 — Kerb chạm đầu / gần nhưng không cắt-không song song (topology cần kiểm tra)", ""]
    touch = [r for r in kerbs if r["relation_class"] == "endpoint_touch"]
    near = [r for r in kerbs if r["relation_class"] == "near_adjacent_not_crossing"]
    md.append(f"- `endpoint_touch` ({len(touch)}): " + ", ".join(f"`{r['osm_id']}`" for r in touch))
    md.append(f"- `near_adjacent_not_crossing` ({len(near)}): " + ", ".join(f"`{r['osm_id']}`" for r in near))
    md.append("- Các trường hợp này có thể là kerb ở góc đường/gap topology hoặc gần đường nhưng không nối; cần kiểm tra node/geometry thực địa trước khi dùng làm barrier.")
    md += ["", "### P2/P3 — Kerb có tag bổ sung bất thường", ""]
    for r in kerb_extra:
        md.append(f"- `{r['osm_id']}` — `{r['raw_tags_json']}`, dài {r['length_m']} m, {r['relation_class']}, trong study={r['in_study_polygon']}; cần xác minh `natural=grassland`/`surface=asphalt`/`tactile_paving` có đúng là barrier hay không.")
    md += ["", "### P3 — Kerb dọc đường (chạy song song)", "",
           f"- {sum(1 for r in kerbs if r['relation_class']=='longitudinal')} kerb `longitudinal` (trong study {sum(1 for r in kerbs if r['relation_class']=='longitudinal' and r['in_study_polygon']=='true')}): "
           "không thấy cắt ngang hình học; cần kiểm tra nếu có kerb cao/chắn lối đi bộ hoặc băng qua đường. Danh sách đầy đủ ở bảng mục 4.1 / CSV.",
           "",
           "### Thiếu dữ liệu entrance/cổng thực địa", "",
           "- PBF bbox-extract có **0 element `entrance=*`** (node/way/relation). Cần khảo sát thực địa hoặc xin danh sách cổng/lối vào chính thức từ VNU/đơn vị quản lý; đối chiếu `docs/reports/vnu-osm-differences.md` (ghi nhận Cổng số 3, Cổng số 4 có trên KML nhưng thiếu `barrier=gate` trên OSM). Không kết luận khu vực không có entrance.",
           ""]
    md += ["## 6. Giới hạn & việc chưa làm", "",
           "- Chưa xác minh thực địa, chưa có ảnh/ngày/vị trí/nguồn quản lý; không có văn bản/nội quy xác nhận quyền đi. Vì vậy mọi barrier vẫn `unknown` (fail-closed).",
           "- Chưa có dữ liệu chiều rộng khe bollard, chiều cao kerb, giờ mở/đóng gate/lift_gate, biển báo; không suy access từ loại barrier.",
           "- PBF extract theo bbox có buffer, không phải toàn bộ khu vực ngoài bbox; `osmium extract --strategy smart` có thể bỏ sót đối tượng ngoài bbox. `entrance=0` chỉ đúng cho snapshot này.",
           "- Không sửa `data/derived/roads-inventory.csv`; không viết topology builder; không tự sửa access policy.",
           ""]
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    with OUT_MD.open("w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md))
    print(f"Wrote {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
