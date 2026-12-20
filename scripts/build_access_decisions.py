"""Build the traceable segment x direction x mode access decision table.

Fail-closed: OSM tags are E0 cues only; without E2 evidence every row stays
`unknown`. Does not modify roads-inventory.csv.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

MODES = ("foot", "motorcycle", "motorcar")
DIRECTIONS = ("forward", "backward")
DECISIONS = ("allowed", "prohibited", "conditional", "unknown")
LIFECYCLE = {
    "under_construction": "under_construction",
    "proposed": "proposed",
}
NON_MOTOR_HIGHWAYS = {"footway", "cycleway", "path"}
INVENTORY_SHA = "AF4756DB412EBC38FC1D208F5D1DD88AF170B3D3BE2103AA2BA09FBE643CA92A"

FIELDS = [
    "osm_way_id",
    "highway",
    "lifecycle_status",
    "mode",
    "direction",
    "decision",
    "evidence_source",
    "reason_code",
    "review_status",
    "evidence_status",
    "review_priority",
    "related_barrier_ids",
    "raw_tags_json",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lifecycle_status(row: dict[str, str]) -> str:
    highway = row["highway"]
    try:
        tags = json.loads(row["raw_tags_json"])
    except json.JSONDecodeError:
        tags = {}
    if highway == "construction":
        return "under_construction"
    if highway == "proposed":
        return "proposed"
    if highway == "residential" and tags.get("proposed") == "service":
        return "unverified_lifecycle"
    return "existing_osm_tagged"


def barrier_links(barriers_path: Path, way_ids: set[str]) -> dict[str, list[str]]:
    links: dict[str, list[str]] = {}
    with barriers_path.open(encoding="utf-8-sig", newline="") as f:
        for b in csv.DictReader(f):
            if b["osm_type"] not in ("node", "way") or b["barrier_type"] == "kerb":
                continue
            related = [w.strip() for w in (b["related_highway_way_ids"] or "").split(",")]
            for wid in related:
                if wid in way_ids:
                    label = (
                        f"{b['osm_type']}:{b['osm_id']}:{b['barrier_type']}"
                        f":{b['crossing_or_longitudinal']}:{b['field_verification_priority']}"
                    )
                    links.setdefault(wid, []).append(label)
    return links


def classify(row: dict[str, str], mode: str, direction: str, barrier_crossing: bool) -> tuple[str, str]:
    """Return (reason_code, review_priority); never returns an allowed decision."""
    highway = row["highway"]
    lifecycle = lifecycle_status(row)
    explicit_tag = False

    if mode == "foot" and row.get("foot"):
        reason, explicit_tag = "NO_E2_EVIDENCE_FOOT_TAG_CUE", True
    elif mode == "motorcycle" and row.get("motorcycle"):
        reason, explicit_tag = "NO_E2_EVIDENCE_MOTORCYCLE_TAG_CUE", True
    elif mode == "motorcar" and row.get("motorcar") == "no":
        reason, explicit_tag = "NO_E2_EVIDENCE_MOTORCAR_NO_CUE", True
    elif mode == "motorcar" and row.get("motorcar") == "destination":
        reason, explicit_tag = "NO_E2_EVIDENCE_MOTORCAR_DESTINATION_CUE", True
    elif mode == "motorcar" and row.get("motorcar"):
        reason, explicit_tag = "NO_E2_EVIDENCE_MOTORCAR_TAG_CUE", True
    elif mode in ("motorcycle", "motorcar") and row.get("motor_vehicle") == "destination":
        reason, explicit_tag = "NO_E2_EVIDENCE_MOTOR_VEHICLE_DESTINATION_CUE", True
    elif mode in ("motorcycle", "motorcar") and highway in NON_MOTOR_HIGHWAYS:
        reason = "NO_E2_EVIDENCE_NON_MOTOR_HIGHWAY_CUE"
    elif barrier_crossing:
        reason = "NO_E2_EVIDENCE_BARRIER_CROSSING_CUE"
    elif lifecycle == "unverified_lifecycle":
        reason, explicit_tag = "NO_E2_EVIDENCE_LIFECYCLE_CONFLICT_CUE", True
    elif lifecycle in LIFECYCLE:
        reason = "NO_E2_EVIDENCE_LIFECYCLE_EXCLUDED_CUE"
    elif row.get("oneway") == "yes" and direction == "backward":
        reason = "NO_E2_EVIDENCE_ONEWAY_BACKWARD_CUE"
    elif row.get("oneway") == "yes":
        reason = "NO_E2_EVIDENCE_ONEWAY_FORWARD_CUE"
    else:
        reason = "NO_E2_EVIDENCE_DEFAULT_UNKNOWN"

    if explicit_tag or barrier_crossing:
        priority = "P1"
    elif reason in (
        "NO_E2_EVIDENCE_NON_MOTOR_HIGHWAY_CUE",
        "NO_E2_EVIDENCE_LIFECYCLE_EXCLUDED_CUE",
        "NO_E2_EVIDENCE_ONEWAY_BACKWARD_CUE",
        "NO_E2_EVIDENCE_ONEWAY_FORWARD_CUE",
    ):
        priority = "P2"
    else:
        priority = "P3"
    return reason, priority


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--roads", default="data/derived/roads-inventory.csv")
    parser.add_argument("--barriers", default="data/derived/barriers-inventory.csv")
    parser.add_argument("--output", default="data/derived/access-decisions.csv")
    parser.add_argument("--summary", default="data/derived/access-decisions-summary.json")
    args = parser.parse_args()

    roads_path, barriers_path = Path(args.roads), Path(args.barriers)
    with roads_path.open(encoding="utf-8-sig", newline="") as f:
        roads = list(csv.DictReader(f))
    way_ids = {r["osm_way_id"] for r in roads}
    links = barrier_links(barriers_path, way_ids)
    barrier_sha = sha256(barriers_path)
    base_source = (
        f"E0:osm-hoa-lac-osm-api-map.xml@sha256:{INVENTORY_SHA};"
        f"roads-inventory.csv;E2:none"
    )

    out_rows: list[dict[str, str]] = []
    for row in roads:
        wid = row["osm_way_id"]
        lifecycle = lifecycle_status(row)
        related = links.get(wid, [])
        barrier_crossing = any(":crossing" in x for x in related)
        src = base_source
        if related:
            src += f";barriers-inventory.csv@sha256:{barrier_sha}"
        barrier_ids = ";".join(related)
        for mode in MODES:
            for direction in DIRECTIONS:
                reason, priority = classify(row, mode, direction, barrier_crossing)
                out_rows.append(
                    {
                        "osm_way_id": wid,
                        "highway": row["highway"],
                        "lifecycle_status": lifecycle,
                        "mode": mode,
                        "direction": direction,
                        "decision": "unknown",
                        "evidence_source": src,
                        "reason_code": reason,
                        "review_status": "pending",
                        "evidence_status": "osm_only",
                        "review_priority": priority,
                        "related_barrier_ids": barrier_ids,
                        "raw_tags_json": row["raw_tags_json"],
                    }
                )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(out_rows)

    summary = {
        "row_count": len(out_rows),
        "ways": len(roads),
        "modes": list(MODES),
        "directions": list(DIRECTIONS),
        "decision_counts": dict(Counter(r["decision"] for r in out_rows)),
        "review_status_counts": dict(Counter(r["review_status"] for r in out_rows)),
        "by_mode": {
            m: dict(Counter(r["decision"] for r in out_rows if r["mode"] == m)) for m in MODES
        },
        "by_direction": {
            d: dict(Counter(r["decision"] for r in out_rows if r["direction"] == d))
            for d in DIRECTIONS
        },
        "by_lifecycle": dict(Counter(r["lifecycle_status"] for r in out_rows)),
        "by_reason_code": dict(Counter(r["reason_code"] for r in out_rows)),
        "by_review_priority": dict(Counter(r["review_priority"] for r in out_rows)),
        "output_sha256": sha256(out_path),
    }
    Path(args.summary).write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
