#!/usr/bin/env python3
"""Rebuild the pinned Hanoi city-wide PBF and its boundary from the local Vietnam snapshot."""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/manifests/osm-hanoi-citywide.json"
INPUT = ROOT / "data/raw/vietnam-261214.osm.pbf"
BOUNDARY = ROOT / "data/boundary/hanoi-citywide-boundary.geojson"
OUTPUT = ROOT / "data/processed/osm/hanoi-citywide.osm.pbf"
EXPECTED_BOUNDARY_TAGS = {
    "name": "Thành phố Hà Nội",
    "name:en": "Hà Nội",
    "boundary": "administrative",
    "admin_level": "4",
    "ISO3166-2": "VN-HN",
    "wikidata": "Q1858",
}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def osmium_path():
    configured = os.environ.get("OSMIUM_BIN")
    candidates = [configured, shutil.which("osmium")]
    if os.name == "nt":
        candidates.append(ROOT / "data/raw/tools/osmium/env/Library/bin/osmium.exe")
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(candidate)
    raise FileNotFoundError("osmium not found; install osmium-tool or set OSMIUM_BIN")


def run(command, *, capture=False):
    return subprocess.run(
        [str(part) for part in command], check=True, text=True,
        encoding="utf-8", errors="replace", capture_output=capture,
    )


def find_boundary_relation(xml_path):
    matches = []
    for _, element in ET.iterparse(xml_path, events=("end",)):
        if element.tag == "relation":
            tags = {tag.get("k"): tag.get("v") for tag in element.findall("tag")}
            if all(tags.get(key) == value for key, value in EXPECTED_BOUNDARY_TAGS.items()):
                matches.append(element.get("id"))
            element.clear()
        elif element.tag in ("node", "way"):
            element.clear()
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one matching Hanoi admin boundary relation, found {matches}")
    return matches[0]


def validate_boundary(path):
    try:
        from shapely.geometry import shape
    except ImportError as error:
        raise SystemExit("Boundary validation requires Shapely; install the project's GIS dependencies") from error

    document = json.loads(Path(path).read_text(encoding="utf-8"))
    features = document.get("features", [])
    if document.get("type") != "FeatureCollection" or len(features) != 1:
        raise ValueError("Boundary export must be a one-feature GeoJSON FeatureCollection")
    feature = features[0]
    if not all(feature.get("properties", {}).get(k) == v for k, v in EXPECTED_BOUNDARY_TAGS.items()):
        raise ValueError("Exported polygon properties do not identify the selected Hanoi boundary")
    geometry = feature.get("geometry") or {}
    if geometry.get("type") not in ("Polygon", "MultiPolygon") or not geometry.get("coordinates"):
        raise ValueError("Boundary export is not a non-empty Polygon/MultiPolygon")
    polygon = shape(geometry)
    if polygon.is_empty or not polygon.is_valid:
        raise ValueError("Boundary geometry is empty or invalid")
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    vertices = 0
    for polygon in polygons:
        if not polygon:
            raise ValueError("Boundary polygon has no rings")
        for ring in polygon:
            if len(ring) < 4 or ring[0] != ring[-1]:
                raise ValueError("Boundary ring is too short or not closed")
            for point in ring:
                if len(point) < 2 or not all(
                    isinstance(value, (int, float)) and not isinstance(value, bool)
                    for value in point[:2]
                ):
                    raise ValueError("Boundary contains invalid coordinates")
                lon, lat = point[:2]
                if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                    raise ValueError("Boundary coordinate is outside WGS84 bounds")
            vertices += len(ring)
    return geometry["type"], len(polygons), vertices


def main():
    if not INPUT.is_file():
        raise FileNotFoundError(f"Pinned input PBF not found: {INPUT}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    input_hash = sha256(INPUT)
    if input_hash != manifest["input"]["sha256"]:
        raise ValueError("Input PBF SHA-256 differs from the pinned manifest; refusing to extract")

    osmium = osmium_path()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    BOUNDARY.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="hanoi-osm-", dir=OUTPUT.parent) as temp:
        temp = Path(temp)
        candidates_pbf, candidates_xml = temp / "admin4.pbf", temp / "admin4.osm"
        relation_pbf = temp / "hanoi-relation.pbf"
        boundary_stage, output_stage = temp / BOUNDARY.name, temp / OUTPUT.name

        run([osmium, "tags-filter", INPUT, "r/boundary=administrative,admin_level=4", "-o", candidates_pbf])
        run([osmium, "cat", candidates_pbf, "-f", "osm", "-o", candidates_xml])
        relation_id = find_boundary_relation(candidates_xml)
        run([osmium, "getid", "-r", "-t", INPUT, f"r{relation_id}", "-o", relation_pbf])
        run([osmium, "export", relation_pbf, "--geometry-types=polygon", "-f", "geojson", "-o", boundary_stage])
        geometry_type, polygon_count, vertex_count = validate_boundary(boundary_stage)
        run([osmium, "extract", "--polygon", boundary_stage, INPUT, "-o", output_stage, "--fsync"])
        info = json.loads(run([osmium, "fileinfo", "-e", "-j", output_stage], capture=True).stdout)
        refs = run([osmium, "check-refs", output_stage], capture=True)
        refs_text = refs.stdout + refs.stderr
        if "Nodes in ways missing: 0" not in refs_text:
            raise ValueError("osmium check-refs did not confirm complete way node references")

        BOUNDARY_STAGE_HASH = sha256(boundary_stage)
        OUTPUT_HASH = sha256(output_stage)
        boundary_stage.replace(BOUNDARY)
        output_stage.replace(OUTPUT)

    counts = info["data"]["count"]
    manifest["boundary"]["osm_id"] = int(relation_id)
    manifest["boundary"]["geojson"].update({
        "geometry_type": geometry_type,
        "polygon_count": polygon_count,
        "vertex_count": vertex_count,
        "valid": True,
        "sha256": BOUNDARY_STAGE_HASH,
    })
    manifest["extraction_strategy"]["command"] = (
        "osmium extract --polygon data/boundary/hanoi-citywide-boundary.geojson "
        "data/raw/vietnam-261214.osm.pbf -o data/processed/osm/hanoi-citywide.osm.pbf --fsync"
    )
    manifest["output"].update({
        "bytes": OUTPUT.stat().st_size,
        "sha256": OUTPUT_HASH,
        "fileinfo": {
            "format": info["file"]["format"],
            "data_bbox": info["data"]["bbox"],
            "timestamp_first": info["data"]["timestamp"]["first"],
            "timestamp_last": info["data"]["timestamp"]["last"],
            "objects_ordered": info["data"]["objects_ordered"],
            "multiple_versions": info["data"]["multiple_versions"],
            "count": {key: counts[key] for key in ("nodes", "ways", "relations")},
        },
    })
    manifest["validation"]["osmium_fileinfo_e"] = "exit 0; format PBF, counts recorded above"
    manifest["validation"]["osmium_check_refs"].update({
        "exit_code": refs.returncode,
        "nodes_in_ways_missing": 0,
    })
    manifest["tool_versions"]["osmium-tool"] = run([osmium, "--version"], capture=True).stdout.splitlines()[0].split()[-1]
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Hanoi relation/{relation_id}: {geometry_type}, {polygon_count} polygon(s), {vertex_count} ring vertices")
    print(f"Extracted {OUTPUT.relative_to(ROOT)}: {counts['nodes']} nodes, {counts['ways']} ways, {counts['relations']} relations")
    print(f"SHA-256: {OUTPUT_HASH}; check-refs: Nodes in ways missing: 0")


if __name__ == "__main__":
    main()
