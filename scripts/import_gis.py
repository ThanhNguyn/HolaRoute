#!/usr/bin/env python3
"""Import the pinned Hanoi PBF as an OSMnx directed street graph."""

import hashlib
import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/manifests/osm-hanoi-citywide.json"
INPUT = ROOT / "data/processed/osm/hanoi-citywide.osm.pbf"
OUTPUT = ROOT / "data/processed/osm/hanoi-citywide.graphml"
WAY_TAGS = (
    "access", "access:conditional", "foot", "foot:conditional", "vehicle",
    "motor_vehicle", "motor_vehicle:conditional", "motorcycle",
    "motorcycle:conditional", "motorcar", "motorcar:conditional", "oneway",
    "junction", "highway", "service", "surface", "smoothness", "maxspeed",
    "lanes", "bridge", "tunnel", "layer", "ford", "width", "tracktype",
)
NODE_TAGS = ("barrier", "crossing", "entrance", "highway", "railway", "traffic_signals")


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def graphml_counts(path):
    counts = {"node": 0, "edge": 0}
    for _, element in ET.iterparse(path, events=("end",)):
        local_name = element.tag.rsplit("}", 1)[-1]
        if local_name in counts:
            counts[local_name] += 1
        element.clear()
    return counts


def main():
    try:
        import networkx as nx
        import osmnx as ox
    except ImportError as error:
        raise SystemExit(
            "OSMnx PBF support is required. Install OSMnx 2.2.0 and its PBF extra "
            "(osmium Python bindings), then rerun this script."
        ) from error

    if not INPUT.is_file():
        raise FileNotFoundError(f"Hanoi PBF not found: {INPUT}; run scripts/fetch_osm.py first")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    input_hash = sha256(INPUT)
    if input_hash != manifest["output"]["sha256"]:
        raise ValueError("Hanoi PBF SHA-256 differs from the manifest; refusing to import")

    ox.settings.useful_tags_way = list(dict.fromkeys([*ox.settings.useful_tags_way, *WAY_TAGS]))
    ox.settings.useful_tags_node = list(dict.fromkeys([*ox.settings.useful_tags_node, *NODE_TAGS]))
    graph = ox.graph.graph_from_pbf(
        INPUT,
        network_type="all",
        simplify=False,
        retain_all=True,
    )
    if not graph or graph.number_of_edges() == 0:
        raise ValueError("OSMnx produced an empty Hanoi street graph")

    # OSMnx adds wall-clock time; remove it so the pinned-snapshot artifact is reproducible.
    graph.graph.pop("created_date", None)
    graph.graph.update({
        "source_id": manifest["source_id"],
        "source_pbf": "data/processed/osm/hanoi-citywide.osm.pbf",
        "source_pbf_sha256": input_hash,
        "boundary_relation_id": str(manifest["boundary"]["osm_id"]),
        "network_type": "all",
        "simplified": "false",
        "retain_all": "true",
        "access_policy": "Raw access tags retained where available; no access permission inferred.",
    })
    nodes, edges = graph.number_of_nodes(), graph.number_of_edges()
    unique_ways = len({
        str(data["osmid"])
        for _, _, data in graph.edges(data=True)
        if "osmid" in data
    })

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix="hanoi-graph-", suffix=".graphml", dir=OUTPUT.parent, delete=False) as temp:
        staged = Path(temp.name)
    try:
        ox.io.save_graphml(graph, filepath=staged)
        parsed = graphml_counts(staged)
        if parsed != {"node": nodes, "edge": edges}:
            raise ValueError(f"GraphML validation counts differ: {parsed}")
        output_hash = sha256(staged)
        output_bytes = staged.stat().st_size
        staged.replace(OUTPUT)
    finally:
        staged.unlink(missing_ok=True)

    manifest["graph_import"] = {
        "status": "imported",
        "tool": "OSMnx",
        "tool_version": ox.__version__,
        "python_networkx_version": nx.__version__,
        "method": "graph_from_pbf",
        "parameters": {
            "network_type": "all",
            "simplify": False,
            "retain_all": True,
            "useful_tags_way": list(WAY_TAGS),
            "useful_tags_node": list(NODE_TAGS),
        },
        "input": {
            "local_file": "data/processed/osm/hanoi-citywide.osm.pbf",
            "sha256": input_hash,
        },
        "output": {
            "local_file": "data/processed/osm/hanoi-citywide.graphml",
            "format": "GraphML",
            "bytes": output_bytes,
            "sha256": output_hash,
            "count": {"nodes": nodes, "directed_edges": edges, "unique_osm_ways": unique_ways},
        },
        "validation": "GraphML parsed successfully; node and edge counts match source graph.",
        "limitations": [
            "This is a highway street graph, not a conversion of every OSM object in the PBF.",
            "OSMnx network_type=all applies its built-in way/access filter; this is not the HolaRoute three-mode access evaluator.",
            "Raw access tags are retained where OSMnx imports them; permission is not inferred and unknown remains unknown.",
            "OSM object version/timestamp/changeset metadata is not carried into the graph; use the source PBF as authoritative provenance.",
            "GraphML is an intermediate artifact, not the final compact CSR representation required by F1.",
        ],
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Imported Hanoi street graph: {nodes} nodes, {edges} directed edges, {unique_ways} OSM ways")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({output_bytes} bytes), SHA-256 {output_hash}")
    print("Access tags are preserved where available; access decisions were not inferred.")


if __name__ == "__main__":
    main()
