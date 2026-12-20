# Graph diagnostics — Hòa Lạc

- Topology edges: `data\processed\hoa-lac-topology-edges.geojson`; topology nodes: `data\processed\hoa-lac-topology-nodes.geojson`.
- Access decisions: `data\derived\access-decisions.csv`.
- Structural connectivity uses node IDs and undirected/weak connectivity; coordinates do not merge identities.
- Directed arcs follow Graph Builder policy: `oneway=yes/true/1` forward only, `oneway=-1` backward only, otherwise both directions.
- Routing eligibility includes only arcs with evaluator decision `allowed`; `conditional`, `unknown`, prohibited and missing decisions are not eligible.
- Per-mode components retain all topology nodes, so isolated counts show vertices left without an allowed incident edge.

## Schema and provenance

Access rows are keyed by `osm_way_id × mode × direction`; decisions are `allowed`, `prohibited`, `conditional`, or `unknown`. Supported modes in the file: `foot`, `motorcar`, `motorcycle`. `pedestrian_bus` is reported unsupported when absent; it is not inferred from `foot`.

The CSV decisions classify source way directions. Each topology segment inherits that decision through `osm_id` (`way/<id>`) and its directed arc orientation. Missing matches are counted separately, not silently converted to `unknown`.

## Structural diagnostics

| Metric | Value |
|---|---:|
| Topology nodes | 1435 |
| Topology edge features | 1768 |
| Directed graph arcs | 3128 |
| Weakly connected components | 62 |
| Largest component (nodes) | 1263 |
| Isolated nodes | 0 |
| Self-loop arcs | 6 |
| Parallel directed edge arcs (same endpoints) | 9 |
| Exact duplicate source segments (same way/part/endpoints) | 3 |
| Invalid node features | 0 |
| Invalid edge features | 0 |

Component sizes (descending): 1263, 24, 13, 7, 5, 5, 4, 4, 4, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1.

## Per-mode diagnostics

Counts are directed graph arcs, including one record per source direction; the eligible graph uses only `allowed` arcs.

| Mode | Allowed | Prohibited | Conditional | Unknown | Missing decision | Eligible nodes | Eligible arcs | Components* | Largest* | Isolated* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| motorcar | 0 | 0 | 0 | 3075 | 53 | 0 | 0 | 1435 | 1 | 1435 |
| motorcycle | 0 | 0 | 0 | 3075 | 53 | 0 | 0 | 1435 | 1 | 1435 |
| foot | 0 | 0 | 0 | 3075 | 53 | 0 | 0 | 1435 | 1 | 1435 |
| pedestrian_bus | — | — | — | — | — | — | — | — | — | — |

* Components and isolated nodes include the full topology node set, including nodes with zero allowed incident edges. `Eligible nodes` counts only endpoints of allowed arcs.

Component-size distribution by mode (size: number of components):

- `motorcar`: 1: 1435.
- `motorcycle`: 1: 1435.
- `foot`: 1: 1435.
- `pedestrian_bus`: unsupported by access evaluator.

## Access coverage and notable findings

- Access rows: 5394; modes represented: foot, motorcar, motorcycle.
- Graph ways absent from access decisions: 24.
- Access ways with no graph edge: 0.
- Invalid source features: 0 nodes, 0 edges.
- `unknown` and `conditional` remain separate from `allowed`; neither creates a routing edge.

### Graph ways absent from access decisions

`1213862157`, `1213862160`, `1241374528`, `1242183438`, `1551903470`, `1569001130`, `1569001131`, `1569001132`, `1569001133`, `1569001134`, `1569907114`, `1569960905`, `1569960906`, `1569960910`, `1570281036`, `1570306250`, `1570306256`, `1570306273`, `1570311895`, `1570311896`, `1570311897`, `1570311898`, `1570314316`, `896412980`

### Access ways with no graph edge

None.

## Limitations and assumptions

- No GraphML build output was present. Diagnostics use the current topology edge/node GeoJSON artifacts and reconstruct directed arcs using `build_graph_from_geojson.py` oneway rules; source topology files are not changed.
- The evaluator currently contains three modes and all its decisions are `unknown` (per the checked CSV); therefore all three eligible graphs have zero edges. This is not a finding that roads are prohibited.
- Evaluator rows classify access only. Lifecycle/status fields are not used to invent a different decision or alter the source topology.
- A way-level decision is propagated to each split segment; this does not evaluate turn restrictions, time conditions, or barrier traversal beyond what the evaluator row encodes.
- Weak components describe structural connectivity, not directed reachability. Coordinates are informational only; topology IDs are graph identity.
