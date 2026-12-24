"""Fetch live OpenStreetMap (ODbL 1.0) enrichment for VNU Hoa Lac.

Produces separate reference artifacts alongside (never replacing):
- data/derived/pois-catalogue.json (VNU KML source)
- data/derived/access-decisions.csv (fail-closed unknown)
- data/manifests/worldbank-hanoi-gtfs.json (2018 historical GTFS)

Outputs:
- data/derived/osm-hoa-lac-enrichment.geojson
- data/derived/osm-hoa-lac-bus-routes.json
- data/manifests/osm-hoa-lac-enrichment.json
"""

from __future__ import annotations

import hashlib
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from shapely.geometry import Point, shape

ROOT = Path(__file__).resolve().parents[1]
STUDY_AREA_PATH = ROOT / "data" / "boundary" / "hoa-lac-study-area.geojson"
OUT_GEOJSON = ROOT / "data" / "derived" / "osm-hoa-lac-enrichment.geojson"
OUT_BUS_ROUTES = ROOT / "data" / "derived" / "osm-hoa-lac-bus-routes.json"
OUT_MANIFEST = ROOT / "data" / "manifests" / "osm-hoa-lac-enrichment.json"

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "HolaRoute/0.1 (VNU-Hanoi academic research)"
BBOX_PAD_DEG = 0.002


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_json_lf(path: Path, payload: dict[str, Any]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return _sha256_bytes(raw)


def _fetch_overpass(query: str) -> dict[str, Any]:
    req = urllib.request.Request(
        OVERPASS_URL,
        data=urllib.parse.urlencode({"data": query}).encode("utf-8"),
        headers={"User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        data: dict[str, Any] = json.loads(resp.read().decode("utf-8"))
    return data


def _classify_kind(tags: dict[str, str]) -> str:
    if tags.get("highway") == "bus_stop":
        return "bus_stop"
    if tags.get("amenity"):
        return f"amenity:{tags['amenity']}"
    if tags.get("building"):
        return f"building:{tags['building']}"
    if tags.get("leisure"):
        return f"leisure:{tags['leisure']}"
    if tags.get("place"):
        return f"place:{tags['place']}"
    if tags.get("office"):
        return f"office:{tags['office']}"
    return "named_poi"


def main() -> None:
    study_fc = json.loads(STUDY_AREA_PATH.read_text(encoding="utf-8"))
    study_poly = shape(study_fc["features"][0]["geometry"])
    minx, miny, maxx, maxy = study_poly.bounds
    bbox = f"{miny - BBOX_PAD_DEG:.5f},{minx - BBOX_PAD_DEG:.5f},{maxy + BBOX_PAD_DEG:.5f},{maxx + BBOX_PAD_DEG:.5f}"

    query = f"""[out:json][timeout:35];
(
  node["name"]({bbox});
  node["highway"="bus_stop"]({bbox});
  way["building"]["name"]({bbox});
  way["amenity"]["name"]({bbox});
  way["leisure"]["name"]({bbox});
);
out tags center meta;
relation["route"="bus"]({bbox});
out meta;"""

    retrieved_at = datetime.now(timezone.utc).isoformat()
    payload = _fetch_overpass(query)
    elements: list[dict[str, Any]] = payload.get("elements", [])

    features: list[dict[str, Any]] = []
    bus_routes: list[dict[str, Any]] = []

    for el in elements:
        el_type = str(el["type"])
        el_id = int(el["id"])
        tags: dict[str, str] = {str(k): str(v) for k, v in el.get("tags", {}).items()}

        if el_type == "relation" and tags.get("route") == "bus":
            members = el.get("members", [])
            stop_count = sum(1 for m in members if "stop" in str(m.get("role", "")))
            way_count = sum(1 for m in members if m.get("type") == "way")
            bus_routes.append(
                {
                    "osm_id": f"relation/{el_id}",
                    "ref": tags.get("ref"),
                    "name": tags.get("name"),
                    "from": tags.get("from"),
                    "to": tags.get("to"),
                    "operator": tags.get("operator"),
                    "network": tags.get("network"),
                    "osm_version": el.get("version"),
                    "osm_timestamp": el.get("timestamp"),
                    "osm_changeset": el.get("changeset"),
                    "member_count": len(members),
                    "stop_role_count": stop_count,
                    "way_member_count": way_count,
                    "source": "OpenStreetMap",
                    "source_url": f"https://www.openstreetmap.org/relation/{el_id}",
                    "evidence_status": "osm_only",
                }
            )
            continue

        if el_type == "node" and "lat" in el and "lon" in el:
            lon, lat = float(el["lon"]), float(el["lat"])
            geom_kind = "node"
        elif el_type == "way" and "center" in el:
            lon, lat = float(el["center"]["lon"]), float(el["center"]["lat"])
            geom_kind = "way_centroid"
        else:
            continue

        in_study = bool(study_poly.contains(Point(lon, lat)))
        name = tags.get("name", "")
        is_bus_stop = tags.get("highway") == "bus_stop"
        if not in_study and not is_bus_stop:
            continue

        features.append(
            {
                "type": "Feature",
                "id": f"{el_type}/{el_id}",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "osm_id": f"{el_type}/{el_id}",
                    "osm_type": el_type,
                    "geometry_kind": geom_kind,
                    "name": name or None,
                    "kind": _classify_kind(tags),
                    "in_study_polygon": in_study,
                    "osm_version": el.get("version"),
                    "osm_timestamp": el.get("timestamp"),
                    "source": "OpenStreetMap",
                    "source_url": f"https://www.openstreetmap.org/{el_type}/{el_id}",
                    "evidence_status": "osm_only",
                    "access_rights_inferred": False,
                },
            }
        )

    features.sort(key=lambda f: (not f["properties"]["in_study_polygon"], f["properties"]["kind"], str(f["id"])))
    bus_routes.sort(key=lambda r: (str(r.get("ref") or ""), str(r["osm_id"])))

    geojson_doc: dict[str, Any] = {
        "type": "FeatureCollection",
        "name": "osm-hoa-lac-enrichment",
        "features": features,
    }
    bus_doc: dict[str, Any] = {
        "source": "OpenStreetMap Overpass API",
        "license": "ODbL 1.0",
        "attribution": "© OpenStreetMap contributors",
        "retrieved_at_utc": retrieved_at,
        "bbox_south_west_north_east": bbox,
        "count": len(bus_routes),
        "routes": bus_routes,
    }

    enrichment_sha = _write_json_lf(OUT_GEOJSON, geojson_doc)
    bus_sha = _write_json_lf(OUT_BUS_ROUTES, bus_doc)

    in_study_count = sum(1 for f in features if f["properties"]["in_study_polygon"])
    bus_stop_count = sum(1 for f in features if f["properties"]["kind"] == "bus_stop")

    manifest: dict[str, Any] = {
        "source_id": "osm-hoa-lac-enrichment-live",
        "source_url": OVERPASS_URL,
        "retrieved_at_utc": retrieved_at,
        "license": "ODbL 1.0",
        "attribution": "© OpenStreetMap contributors",
        "study_area_source": "data/boundary/hoa-lac-study-area.geojson",
        "bbox_pad_deg": BBOX_PAD_DEG,
        "bbox_south_west_north_east": bbox,
        "outputs": {
            "enrichment_geojson": {
                "path": "data/derived/osm-hoa-lac-enrichment.geojson",
                "sha256": enrichment_sha,
                "feature_count": len(features),
                "in_study_polygon_count": in_study_count,
                "perimeter_bus_stop_count": len(features) - in_study_count,
                "bus_stop_total_count": bus_stop_count,
            },
            "bus_routes_json": {
                "path": "data/derived/osm-hoa-lac-bus-routes.json",
                "sha256": bus_sha,
                "route_relation_count": len(bus_routes),
                "unique_refs": sorted({str(r["ref"]) for r in bus_routes if r.get("ref")}),
            },
        },
        "evidence_status": "osm_only",
        "access_rights_inferred": False,
        "known_gaps": [
            "Dữ liệu enrichment bổ sung từ OSM (ODbL 1.0); không thay thế data/derived/pois-catalogue.json (VNU KML).",
            "Các relation route=bus (gồm E06TC, E07TC, 71, 74, 88, 89, 107, 117, 119) chỉ chứa metadata/tuyến OSM, không có timetable GTFS (giờ chạy từng chuyến).",
            "Không suy diễn quyền lưu thông (access) từ các feature này; access-decisions.csv vẫn fail-closed.",
            "Chưa có dữ liệu vị trí xác thực trên OSM cho 3 điểm từ sơ đồ VNU-LIC: Trung tâm Thư viện và Tri thức số (tạm/chính) và Khu QG-04.",
        ],
    }
    _write_json_lf(OUT_MANIFEST, manifest)

    print(
        f"Wrote {len(features)} enrichment points ({in_study_count} in study, "
        f"{len(features) - in_study_count} perimeter bus stops) and {len(bus_routes)} bus route relations."
    )


if __name__ == "__main__":
    main()
