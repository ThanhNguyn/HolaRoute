# OSM Hanoi city-wide benchmark graph — validation report

## Scope

- Benchmark topology graph for N2 data preparation; not the Hòa Lạc product graph.
- Built from the pinned OSMnx GraphML snapshot without reloading OSM.
- No access decisions are inferred; raw `unknown` facts are not promoted to `allowed`.
- No travel-time weights, query set, Dijkstra/ALT/CH code, benchmark harness, or OSRM installation are included.

## Input verification

- Source manifest: `data/manifests/osm-hanoi-citywide.json` (SHA-256 `49b011b001512e6efb38be4b6f8d0aa0a94dd4df82353345e2eaea71d7f84243`).
- Source PBF: `data/processed/osm/hanoi-citywide.osm.pbf` (23358093 bytes, SHA-256 `8f264e408b2c541e43f120489a0fbebc046c1f81af3684a9996f9f78b00e3e85`).
- Source GraphML: `data/processed/osm/hanoi-citywide.graphml` (828454695 bytes, SHA-256 `a08a2daf233358db0dbf1c18d017505fbf8cc2fc8c94f30a47902325d57e82d2`).
- Source counts: 1,065,435 nodes, 2,256,523 directed edges, 207,831 unique OSM ways.
- GraphML edgedefault: `directed`; source CRS: `epsg:4326`; `network_type=all`, `simplified=false`, `retain_all=true`.
- Self-loops: 0; duplicate directed endpoint pairs (parallel arcs): 0.

## Output artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `hanoi-citywide.hrag` | 55408037 | `6d31ad506ac3ac237bc5320c90970ff91117ffaa562398a5a902d46d4e2147c8` |
| `hanoi-citywide-distance.hrwd` | 18052200 | `7d826d7bffd9dfe6df04caf17ea49bc110a12d9750c2a7c536e224a0b5f08d3a` |

## Graph representation

- Format: HRAG v1 compact directed CSR (writer/reader `engine/formats/adjacency.py`), schema metadata `benchmark-graph-1`.
- Nodes: 1,065,435; directed edges: 2,256,523; directed: yes.
- Edge order: deterministic sort by `(source index, target index, way_id, direction, segment)`.
- Direction mapping: +1 along the OSMnx base path (1,160,123 arcs), -1 for synthetic reversed arcs (1,096,400).
- Ways mapped as paths: 206,212; closed ways mapped as cycles: 1,619.
- Parallel arcs are preserved, never deduplicated. Each edge retains OSM node IDs, OSM way ID, direction and segment index.

## Distance weights

- Sidecar: `hanoi-citywide-distance.hrwd` (HRWD v1 little-endian (magic 4s, version uint16, flags uint16, edge_count uint64, then float64 per CSR edge)); entry count: 2,256,523 (aligned 1:1 with CSR edge index order).
- Units/CRS: metres on `EPSG:32648`; computation: Euclidean chord length between projected edge endpoint nodes, rounded to 0.001 m.
- Weight stats (m): min 0.01, max 1718.728, mean 28.975, sum 65383783.086; negative: 0; non-finite: 0.
- Travel-time weight sidecar: not produced. No mode/speed profile and benchmark objective semantics have been agreed for N2; no travel-time or placeholder values were written.

## Validation checks

- Round-trip read/write check: PASS.
- Node/edge count check: PASS.
- Weight count/alignment check: PASS.
- Finite/non-negative weight check: PASS.
- Parallel-arc preservation check: PASS.
- Source node/way/direction/segment mapping check: PASS.

## Access and dataset limitations

- OSMnx `network_type=all` applies OSMnx's built-in way filter; it is not the HolaRoute three-mode access evaluator and does not grant permission for any mode.
- Raw access tags remain unchanged in the source artifacts; this benchmark graph does not interpret them and does not infer access for foot, motorcycle or motorcar.
- The GraphML snapshot has no per-edge geometry and no original way segment indices; lengths are straight projected segment chords between OSM nodes, and directions/segments follow OSMnx's emitted path (oneway=-1 paths were already reversed by OSMnx). Closed-way segment origins use the smallest node ID in the cycle.

## Blockers and not performed

- Travel-time weights are intentionally omitted: no agreed mode/speed profile or benchmark objective semantics for N2; no placeholder values were written.
- OSM access is not evaluated or inferred; benchmark graph does not decide permissions for foot/motorcycle/motorcar and does not modify Hòa Lạc access decisions.
- GraphML has no per-edge geometry; distance weights are EPSG:32648 straight segment chords between OSM nodes, not full polyline lengths.
- GraphML does not carry original OSM segment indices or pre-reversal oneway=-1 orientation; segment/direction mapping follows OSMnx's emitted path and deterministic cycle origin.
- No N2 benchmark run, query set, Dijkstra/ALT/CH implementation, benchmark harness, or OSRM installation was performed.

Reproduce with: `python scripts/build_hanoi_benchmark_graph.py`.
