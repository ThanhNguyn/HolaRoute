# DIMACS 9th USA-road FLA benchmark graph — validation report

## Scope

- Compact N2 benchmark graph input derived from the validated DIMACS 9th USA-road FLA distance and travel-time files.
- Separate from the OSM Hà Nội graph and the Hòa Lạc product graph; no OSM way/direction/segment semantics are fabricated.
- Every directed arc is preserved, including parallel arcs and exact duplicates; no deduplication was performed.
- Weights remain original DIMACS integers; no unit/scale conversion, CRS inference, query set, or benchmark was produced.

## Source verification

- Source manifest: `data/manifests/dimacs-usa-road-d-fla.json` (SHA-256 `c4d2508269309ccb8491fdd80ff474ae11a5cb82bc22ea20d47914c27de87f71`).
- Source validation report: `data/reports/dimacs9-fla-validation.json` (SHA-256 `9397325d2bfac46bff14467ead1b499354dfa3e41b85dfc12b6e600083bfa0fe`).
- Distance source: `data/raw/dimacs9-fla/USA-road-d.FLA.gr.gz` (14448759 bytes, SHA-256 `a42e4e71e3d46eaf9a1d33270aa69d52207b75521525774bde1ac4c8fe804d47`).
- Travel-time source: `data/raw/dimacs9-fla/USA-road-t.FLA.gr.gz` (14807799 bytes, SHA-256 `a316684184e78276c40828cdb2b5c098b315a9eb2f71a8f02e6220973af87658`).
- Coordinates source: `data/raw/dimacs9-fla/USA-road-d.FLA.co.gz` (9062784 bytes, SHA-256 `d81d48c37a02b7e92bc658de0c8c6b18bb81f8ce381f9ed5665b4f6d0cded131`); header count 1,070,376; not embedded in CSR.
- Counts match source manifest/report: 1,070,376 nodes and 2,712,798 directed arcs per graph.

## Output artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `dimacs9-fla-distance.dcsr` | 41116862 | `396cee049ab6c6fed682ea0d3dd7657864fa568a1aab2480aae6f03fc93b4d17` |
| `dimacs9-fla-travel-time.dcsr` | 41116865 | `8dffc3803359243877ae70862d9834e819aafc7198d3a77e5104773a6d831337` |
| `dimacs9-fla-arc-map.dmap` | 10851409 | `ebc4e09e83157e01d08c6cd326b8cc6b4c7845da5fc10ff9d624020146eaaf18` |

## CSR format and node/arc mapping

- Format `DCSR v1 compact directed CSR with aligned int64 weights` (little-endian): header + UTF-8 JSON metadata + `offsets` uint64 `(N+1)` + `targets` uint32 `M` + `weights` int64 `M`.
- Edge order: arcs stably sorted by source node index, preserving original source arc order within each source node; edge ID is its CSR index `0..M-1`.
- Node mapping: DIMACS 1-based node ID `n` maps to CSR index `n - 1`; CSR index `i` maps to DIMACS node ID `i + 1` (all nodes `1..1070376`).
- Distance graph `dimacs9-fla-distance.dcsr`: 2,712,798 arcs; integer weights min 1, max 214013, sum 5543504208, zero 0.
- Travel-time graph `dimacs9-fla-travel-time.dcsr`: 2,712,798 arcs; integer weights min 1, max 535032, sum 13125118208, zero 0.
- Arc mapping `dimacs9-fla-arc-map.dmap` (format `DMAP v1 little-endian (header + UTF-8 metadata + uint32[edge_count])`): for distance CSR edge `i`, uint32 value `mapping[i]` is the travel-time CSR edge with the same ordered endpoint pair, paired by occurrence rank in original source arc order.
- Source global arc endpoint order identical: True; mapping is identity: True (2,712,798/2,712,798 edges).

### Parallel/duplicate arc counts

| Graph | Arcs | Unique ordered pairs | Duplicate extra arcs | Pairs with >1 arc | Max multiplicity | Exact duplicate arcs | Parallel differing weight |
|---|---:|---:|---:|---:|---:|---:|---:|
| distance | 2,712,798 | 2,687,902 | 24,896 | 24,436 | 3 | 24,896 | 0 |
| travel-time | 2,712,798 | 2,687,902 | 24,896 | 24,436 | 3 | 23,824 | 1,072 |

## Validation checks

- Round-trip CSR/map read/write check: PASS.
- Source node/arc count check: PASS.
- Weight preservation and alignment check: PASS.
- All-arc preservation (no deduplication) check: PASS.
- Distance/travel-time topology equivalence check: PASS.
- Arc mapping endpoint/bijection check: PASS.
- Summary: **PASS**.

## Limitations and not performed

- No official N2 query set, protocol, or benchmark run was produced; query distribution/protocol must be locked with methodology first.
- DIMACS weights are stored as original integers; challenge9 documentation does not verify units/scale (units.verified_from_source=false), so no conversion to metres or seconds was applied.
- Coordinates were verified by checksum/header count only and are not embedded; no CRS or coordinate scale was inferred.
- This format is a dedicated DIMACS CSR (`DCSR`) because HRAG requires OSM way_id/direction/segment semantics; HRAG was not reused and no OSM metadata was fabricated.
- No routing algorithm, CH/Dijkstra implementation, benchmark harness, or query-set integration was changed or performed in this task.
- Arc pairing for parallel arcs relies on occurrence order within identical ordered endpoint pairs in the source files; the real sources have identical global endpoint order, but DIMACS provides no independent arc IDs.

Reproduce with: `python scripts/build_dimacs_benchmark_graph.py`.
