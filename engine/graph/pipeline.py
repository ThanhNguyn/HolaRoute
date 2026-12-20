"""Build Phase 3 graph package and graph-build report from roads inventory.

Usage::

    python -m engine.graph.pipeline \
        --inventory data/derived/roads-inventory.csv \
        --output-dir data/processed/graphs \
        --report docs/reports/graph-build-report.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from engine.graph.access.policy import MODES, evaluate_access
from engine.graph.build import SourceWay, build_graph, load_inventory_ways
from engine.graph.packaging import (
    ACCESS_POLICY_VERSION,
    PACKAGE_SCHEMA_VERSION,
    load_package,
    package_graph,
    verify_reload,
)
from engine.graph.weights.model import SPEED_PROFILES, default_time_profile

DATASET_ID = "hoa-lac"
SNAPSHOT_ID = "osm-hoa-lac-2026-12-13"


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    inventory_path = args.inventory.resolve()
    ways, _ = load_inventory_ways(inventory_path)
    source_sha = sha256(inventory_path)
    graph_result = build_graph(
        ways,
        dataset_id=DATASET_ID,
        snapshot_id=SNAPSHOT_ID,
        verified_access=False,
    )
    graph = graph_result.graph
    way_tags = {way.osm_way_id: way.tags for way in ways}
    source_meta = {
        "inventory_file": args.inventory.as_posix(),
        "inventory_sha256": source_sha,
        "inventory_rows": len(ways),
        "evidence_gate": "verified_access=False (fail-closed; inventory access_status=unknown)",
    }
    manifest = package_graph(
        graph,
        args.output_dir,
        dataset_slug=args.dataset_slug,
        dropped_ways=graph_result.dropped_ways,
        source_meta=source_meta,
        way_tags=way_tags,
    )
    loaded = load_package(args.output_dir)
    verify_reload(graph, loaded, way_tags=way_tags)
    preview = tag_rule_preview(ways)
    report = render_report(manifest, graph_result, ways, preview, args)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(report, encoding="utf-8", newline="\n")
    print(
        json.dumps(
            {
                "nodes": manifest["counts"]["nodes"],
                "directed_edges": manifest["counts"]["directed_edges"],
                "artifacts": len(manifest["artifacts"]),
                "profiles": {mode: manifest["modes"][mode]["profile_status"] for mode in MODES},
                "reload_verified": True,
            },
            ensure_ascii=False,
        )
    )
    return 0


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--inventory",
        type=Path,
        default=Path("data/derived/roads-inventory.csv"),
        help="Phase 1 roads inventory CSV",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/processed/graphs"),
        help="Package output directory",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("docs/reports/graph-build-report.md"),
        help="Generated Markdown report path",
    )
    parser.add_argument("--dataset-slug", default="hoa-lac")
    return parser.parse_args(argv)


def tag_rule_preview(ways: list[SourceWay]) -> dict[str, dict[str, Any]]:
    """Count tag-rule interpretations WITHOUT evidence gating (report context only)."""
    counts: dict[str, dict[str, Any]] = {}
    for mode in MODES:
        states: Counter[str] = Counter()
        reasons: Counter[str] = Counter()
        for way in ways:
            segments = len(way.node_ids) - 1
            for direction in ("forward", "backward"):
                decision = evaluate_access(way.tags, mode, direction)
                states[decision.state] += segments
                reasons[decision.reason_codes[0]] += segments
        counts[mode] = {
            "states": dict(sorted(states.items())),
            "top_reasons": reasons.most_common(8),
        }
    return counts


def render_report(
    manifest: dict[str, Any],
    graph_result: Any,
    ways: list[SourceWay],
    preview: dict[str, dict[str, Any]],
    args: argparse.Namespace,
) -> str:
    lines: list[str] = []
    add = lines.append
    add("# Báo cáo build graph — Phase 3 (Hòa Lạc)")
    add("")
    add("> **Nguồn sinh:** `python -m engine.graph.pipeline` (tự động từ `data/derived/roads-inventory.csv`).  ")
    add("> **Phạm vi:** phần Trí — 3.1, 3.3, 3.4, 3.6 (mô hình đồ thị, access policy, weights, đóng gói, transit model).  ")
    add("> **Cảnh báo dữ liệu:** mọi tốc độ/thời gian là **giả định mô hình chưa hiệu chuẩn**, không phải số đo hay traffic realtime.  ")
    add(f"> **Cảnh báo access:** inventory hiện có `access_status=unknown` cho toàn bộ {manifest['source']['inventory_rows']} way; pipeline fail-closed nên **0 cạnh được đưa vào profile định tuyến**. Đây là trạng thái chặn dữ liệu, không phải kết luận đường bị cấm.")
    add("")
    add("## 1. Đầu vào và nguyên tắc dựng")
    add("")
    source = manifest["source"]
    add(f"- File nguồn: `{source['inventory_file']}` (SHA-256 `{source['inventory_sha256']}`, {source['inventory_rows']} way).")
    add("- Chỉ giữ way thuộc hiện trạng: loại `highway=construction/proposed/planned/abandoned/...`, `area=yes`, `provenance_status=planned_2019`.")
    add("- Mỗi đoạn giữa hai OSM node liên tiếp sinh **2 cạnh có hướng độc lập** (`+1` và `-1`); oneway/access nằm trong quyết định theo từng mode và hướng, không ẩn trong thuộc tính edge.")
    add("- Length tính trên `EPSG:32648` (UTM 48N), làm tròn tới milimét; geometry kiểm khớp node trong tolerance 0.5 m.")
    add("- Graph hiện dùng chuỗi node của way nguồn; tách giao cắt hình học/cầu vượt/hầm là deliverable 3.2 của Thịnh (`scripts/build_topology.py`) và chưa được gộp vào pipeline này.")
    add("")
    add("## 2. Kết quả topology và lọc hiện trạng")
    add("")
    counts = manifest["counts"]
    dropped_reasons = Counter(item["reason"] for item in manifest["dropped_source_ways"])
    add(f"- Node canonical: **{counts['nodes']}**; cạnh có hướng: **{counts['directed_edges']}**; POI (tách khỏi node): **{counts['pois']}**; virtual snap node: **{counts['virtual_snap_nodes']}**.")
    add(f"- Way bị loại khỏi graph hiện trạng: **{len(manifest['dropped_source_ways'])}** " + ", ".join(f"{reason}={number}" for reason, number in sorted(dropped_reasons.items())))
    layer_counts = Counter(edge.layer for edge in graph_result.graph.edges.values())
    add("- Phân bố layer của cạnh: " + ", ".join(f"layer {layer}: {number} cạnh" for layer, number in sorted(layer_counts.items())))
    add("")
    add("## 3. Access policy — allowed / prohibited / conditional / unknown")
    add("")
    add("Quy tắc ưu tiên (cụ thể thắng tổng quát): `foot` → `access`; `motorcycle`/`motorcar` → tag riêng mode → `motor_vehicle` → `vehicle` → `access` → mặc định theo `highway`; sau đó xét `*:conditional`, `oneway`/`oneway:<mode>`/`junction=roundabout` và barrier. Chi tiết ở `docs/architecture/access-policy.md`.")
    add("")
    add("### 3.1. Kết quả trên graph đã áp evidence gate (dùng cho profile định tuyến)")
    add("")
    add("Tất cả dòng inventory có `access_status=unknown` nên `verified_access=False`: quyết định `allowed` theo tag bị hạ thành `unknown` với reason `EVIDENCE_UNVERIFIED`. Chỉ cạnh có `state=allowed` mới vào profile.")
    add("")
    add("| Mode | allowed | prohibited | conditional | unknown | allowed_edges vào profile |")
    add("|---|---:|---:|---:|---:|---:|")
    for mode in MODES:
        info = manifest["modes"][mode]
        states = info["states"]
        add(
            f"| {mode} | {states.get('allowed', 0)} | {states.get('prohibited', 0)} | "
            f"{states.get('conditional', 0)} | {states.get('unknown', 0)} | {info['allowed_edges']} |"
        )
    add("")
    add("### 3.2. Lý do hàng đầu trên cạnh canonical (đã gate)")
    add("")
    add("| Mode | Top reason codes (số cạnh) |")
    add("|---|---|")
    for mode in MODES:
        reasons = manifest["modes"][mode]["reasons"]
        top = ", ".join(f"`{reason}`={number}" for reason, number in sorted(reasons.items(), key=lambda item: (-item[1], item[0]))[:6])
        add(f"| {mode} | {top or '—'} |")
    add("")
    add("### 3.3. Diễn giải tag thuần (chỉ tham khảo, KHÔNG phải quyền lưu thông và KHÔNG dùng định tuyến)")
    add("")
    add("Bảng dưới bỏ evidence gate để thấy policy sẽ xếp loại ra sao nếu các way được xác minh; số đếm theo đoạn × hướng.")
    add("")
    add("| Mode | allowed | prohibited | conditional | unknown | Top reason đầu tiên |")
    add("|---|---:|---:|---:|---:|---|")
    for mode in MODES:
        states = preview[mode]["states"]
        top = ", ".join(f"`{reason}`={number}" for reason, number in preview[mode]["top_reasons"][:4])
        add(
            f"| {mode} | {states.get('allowed', 0)} | {states.get('prohibited', 0)} | "
            f"{states.get('conditional', 0)} | {states.get('unknown', 0)} | {top} |"
        )
    add("")
    add("## 4. Artifact đã đóng gói (F1 adjacency + weights sidecar + manifest)")
    add("")
    add(f"- Package schema: `{PACKAGE_SCHEMA_VERSION}`; graph schema: `{manifest['graph_schema_version']}`; access policy: `{ACCESS_POLICY_VERSION}`.")
    add(f"- Manifest: `{(args.output_dir / 'manifest.json').as_posix()}`.")
    add("")
    add("| Artifact | Vai trò | Nodes | Edges | Bytes | SHA-256 |")
    add("|---|---|---:|---:|---:|---|")
    for item in manifest["artifacts"]:
        add(
            f"| `{item['path']}` | {item['kind']} | {item['nodes']} | {item['edges']} | "
            f"{item['bytes']} | `{item['sha256']}` |"
        )
    add("")
    for mode in MODES:
        info = manifest["modes"][mode]
        add(f"- Profile `{mode}`: trạng thái `{info['profile_status']}`, {info['allowed_edges']} cạnh được phép.")
    add("")
    add("### 4.1. Trọng số, speed/time profile và FIFO (F5)")
    add("")
    add("| Mode | Speed nền (km/h) | Nguồn/giả định | FIFO edges checked | FIFO violations | Giới hạn base time (s) |")
    add("|---|---:|---|---:|---:|---:|")
    for mode in MODES:
        mode_info = manifest["modes"][mode]
        fifo = mode_info["fifo"]
        limit = "không giới hạn" if fifo["max_base_time_s"] is None else f"{fifo['max_base_time_s']}"
        add(
            f"| {mode} | {SPEED_PROFILES[mode].base_speed_kmh} | {SPEED_PROFILES[mode].source} | "
            f"{fifo['edges_checked']} | {fifo['violations']} | {limit} |"
        )
    add("")
    add("- `shortest` dùng `length_weight` (m); `fastest` dùng `time_weight` (s) từ speed profile có cap `maxspeed` OSM nếu parse được. Hai trọng số lưu riêng trong sidecar `.hrw`.")
    add("- F5 dùng travel-time factor tuyến tính theo thời điểm khởi hành (giả định khung 06:30–09:00, 15:30–18:30; không phải đo lường); FIFO được kiểm giải tích trên từng đoạn tuyến tính, không lấy mẫu rời rạc.")
    add("- Profile `foot` giữ factor phẳng 1.0; `motorcycle`/`motorcar` factor cao điểm 1.35 với ramps 30 phút.")
    add("")
    add("### 4.2. Nạp lại và đối chiếu")
    add("")
    add("- Pipeline gọi `load_package` + `verify_reload` trên thư mục vừa ghi: checksum, kích thước, thứ tự node/cạnh, hướng, source mapping và từng trọng số `(length_weight, time_weight)` khớp bản trong bộ nhớ (PASS).")
    add("")
    add("## 5. Transit model (F7)")
    add("")
    add("- Module `engine/graph/transit/`: đọc GTFS đã chuẩn hoá, sinh connections theo `stop_times` đã sort `stop_sequence`, giữ `service_id`/calendar/calendar_dates/timezone, transfers và walk links stop–stop / road node–stop (khoảng cách thẳng, giả định; ghi rõ giới hạn).")
    add("- Không đóng gói artifact GTFS Hòa Lạc/Hà Nội tại bước này vì zip thô World Bank 2018 không nằm trong workspace và bản thân feed là lịch sử 2018, không phải lịch hiện hành; model được kiểm bằng fixture GTFS trong test.")
    add("")
    add("## 6. Hạn chế và việc còn lại")
    add("")
    add(f"1. **Blocker access (high):** toàn bộ {manifest['source']['inventory_rows']} way trong inventory vẫn `access_status=unknown`; cần evidence đã xác minh theo way × mode × direction trước khi bật route. Khi có, truyền `verified_access` theo bản ghi đã duyệt (hiện evaluator nhận cờ tổng; cần mở rộng theo từng way/direction ở bước tích hợp evidence).")
    add("2. **Topology 3.2 (high):** pipeline chưa tách tại giao cắt hình học/cầu vượt/hầm; các crossing không chung OSM node chưa nối; barrier node/entrance không có trong CSV inventory. Chờ `scripts/build_topology.py` của Thịnh để đầu vào canonical đầy đủ.")
    add("3. **Tốc độ (medium):** speed/F5 factors là giả định chưa hiệu chuẩn; cần số liệu khảo sát/nguồn trước khi công bố ETA.")
    add("4. **Transit (medium):** GTFS hiện có là lịch sử 2018 và chưa có zip trong workspace; walk links đang là khoảng cách thẳng, cần thay bằng đường đi bộ thực tế khi tích hợp.")
    add("5. **Barrier/conditional:** barrier/conditional được evaluator xử lý fail-closed (không vào default route) và đã test bằng fixture; dữ liệu hiện trường chưa có để áp dụng.")
    add("")
    add("## 7. Kiểm thử và tái lập")
    add("")
    add("```bash")
    add("python -m engine.graph.pipeline")
    add("pytest tests/test_phase3_graph_model.py tests/test_phase3_access.py tests/test_phase3_weights.py tests/test_phase3_transit.py tests/test_phase3_packaging.py")
    add("```")
    add("")
    add("Fixtures: `tests/fixtures/graph/model-cases.json`, `tests/fixtures/graph/access-cases.json`, `tests/fixtures/graph/weights-cases.json`, `tests/fixtures/graph/gtfs/`.")
    add("")
    return "\n".join(lines)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
