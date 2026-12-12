# HolaRoute

**An Intelligent Campus Routing and Optimization Engine for VNU Hoa Lac**

HolaRoute is a graph-based routing project inspired by the ViRoute assignment (Topic 18) in the Discrete Mathematics course at the Vietnam Japan University, VNU. The project uses **VNU Hoa Lac campus as its primary interactive demonstration area**, while retaining city-scale and standard road-network datasets for algorithm evaluation.

> **Project status:** Initial repository and specification. Dataset coverage, routing algorithms, and benchmark results have not yet been validated or implemented.

<p align="center">
  <strong>Map data → Directed weighted graph → Routing algorithms → Interactive route visualization</strong>
</p>

## 1. Project goals

HolaRoute aims to turn core graph-theory concepts into a working routing engine and an explorable map interface.

- Model real road and footpath networks as directed, weighted graphs.
- Find routes between map points or searched addresses.
- Compare baseline shortest-path algorithms with preprocessing-based acceleration.
- Support transport profiles, restricted areas, departure-time traffic profiles, alternative routes, and public-transit journeys.
- Visualize explored vertices and benchmark correctness, preprocessing cost, query latency, and search effort.

The initial geographic focus is **VNU Hoa Lac campus**. Campus data is a useful contained environment for validating map interactions and graph construction. It is not a substitute for the assignment's larger Hanoi/Ho Chi Minh City and DIMACS benchmarks.

## 2. Assignment scope

The project is based on **Topic 18 — ViRoute: Urban Routing on OpenStreetMap Data**, Group D (Graph Theory), in the course handout *DANH SÁCH BÀI TẬP LỚN.pdf*, printed pages 40–41.

| Item | Assignment specification |
|---|---|
| Product | Web map routing application |
| Course concepts | Shortest paths; routing on maps in Vietnam; graph representations |
| Suggested team size | 3–4 students |
| Difficulty | ★★★★ — Very difficult |
| Suggested core | Python or C++ |
| Suggested data tooling | OSMnx |
| Suggested API | FastAPI |
| Suggested frontend | React + Leaflet |

The assignment describes a city routing service on OpenStreetMap data, with progressively faster algorithms and support for one-way roads, transport modes, and time-dependent congestion.

## 3. Geographic and data strategy

### 3.1 Primary demonstration: VNU Hoa Lac

Start with a coverage audit of OpenStreetMap before implementing routing or polishing the interface.

The audit should establish whether the selected campus extract contains usable:

- Driveable roads and their directionality.
- Footways, pedestrian paths, and pedestrian connections.
- Intersections and connected graph topology.
- Relevant buildings, entrances, and points of interest.
- Road/access attributes needed to construct transport-specific graphs.

OSM is the primary source for routable geometry and attributes. VNU campus maps, master-plan materials, and available campus transport information may be used as supplementary references, but should not silently override OSM topology.

**Important:** Coverage is not assumed. Missing roads, disconnected paths, entrances, or incomplete tags must be documented. Any manually added or corrected feature must be traceable to its source and clearly distinguished from raw OSM data.

### 3.2 City-scale evaluation

The assignment's scale requirements need larger graphs in addition to the campus demo:

- A full-city OpenStreetMap graph for **Hanoi or Ho Chi Minh City**.
- A DIMACS 9th Implementation Challenge road graph at approximately **10^6 vertices**, for example `USA-road-d.FLA`.

These datasets are intended for performance and preprocessing evaluation. The VNU campus dataset remains the product's focused demonstration area.

### 3.3 Public transit

The target is a multimodal walking–bus journey using public GTFS data. First check whether a suitable open GTFS feed exists for a Vietnamese city. If one is not available, the assignment explicitly permits using a city with an open GTFS feed.

Campus electric-bus route diagrams or other VNU transport references can be investigated as supplementary material. A diagram is not automatically a GTFS feed: stops, coordinates, trips, stop times, and route relationships need to be digitized and validated before they can be used for timetable routing.

### 3.4 Data provenance

For each dataset, record:

- Source and download/query date.
- Geographic coverage and extraction boundary.
- License and attribution requirements.
- OSM tags and filtering rules used to build each transport profile.
- Preprocessing steps and graph statistics.
- Known gaps, manual edits, and limitations.

Respect OpenStreetMap attribution and the applicable ODbL obligations. Do not commit large raw extracts or generated graph binaries without first deciding how they should be distributed; document reproducible download and preprocessing steps instead.

## 4. Mathematical model

Represent the road network as a directed weighted graph:

`G = (V, E, w)`

- `V`: road intersections or routing states.
- `E`: directed road/path segments; direction encodes one-way restrictions and permitted movement.
- `w(e)`: edge cost, such as distance or travel time.

For a query `(s, t)`, find a path `P` minimizing:

`w(P) = Σ(e ∈ P) w(e)`

For time-dependent routing, edge travel time is `w_e(θ)`, where `θ` is the departure time. The FIFO condition is:

`θ₁ ≤ θ₂  ⇒  θ₁ + w_e(θ₁) ≤ θ₂ + w_e(θ₂)`

For transit, a connection is represented by a departure stop, arrival stop, departure time, and arrival time belonging to a trip. The objective is the earliest-arrival journey, including walking and transfer time.

## 5. Functional requirements

| ID | Requirement |
|---|---|
| F1 | Download and preprocess OSM data for a district or city; build directed adjacency lists and store a compact binary representation. |
| F2 | Select origin and destination on the map or search by address; display the route, distance, and estimated travel time. |
| F3 | Offer car, motorbike, and walking profiles with different access rules and speeds; allow the user to avoid a drawn area. |
| F4 | Visualize the vertices explored by each algorithm so their search behavior can be compared. |
| F5 | Route according to departure time using time-of-day speed profiles for peak traffic. |
| F6 | Generate `k` non-repeating alternative routes and filter alternatives that are nearly identical. |
| F7 | Support multimodal walking–bus routing from public GTFS data; display the itinerary and transfers. |

## 6. Algorithms and proof obligations

The algorithm implementations and their correctness arguments are central coursework deliverables. Using an existing routing engine as the implementation of the core algorithms would not satisfy that goal.

| ID | Algorithm / task | Required reasoning |
|---|---|---|
| T1 | Dijkstra with a priority queue | Prove the invariant that every settled vertex has its true shortest-distance label; analyze `O((|V| + |E|) log |V|)`. |
| T2 | A* with great-circle distance divided by maximum speed | Prove heuristic consistency, that consistency implies admissibility, and that consistent A* returns a shortest path. |
| T3 | Bidirectional Dijkstra, ALT landmarks, and Contraction Hierarchies (CH) | Prove ALT lower bounds using the triangle inequality and prove query correctness; explain the CH up-down path property in the shortcut-augmented hierarchy. |
| T4 | Time-dependent Dijkstra | Prove correctness under FIFO and provide a counterexample when FIFO is violated. |
| T5 | Yen's algorithm for `k` loopless shortest paths | Prove correctness and analyze `O(k|V|(|E| + |V| log |V|))`. |
| T6 | Connection Scan Algorithm (CSA) or RAPTOR for earliest arrival | Prove correctness and compare against Dijkstra on a time-expanded graph. |

The project should keep algorithm implementations independently testable, with a common interface for route results and instrumentation.

## 7. Acceptance criteria and benchmarks

These are the assignment's target criteria, not results already achieved by this repository.

| ID | Acceptance target |
|---|---|
| N1 | Across **10^4 random queries**, all algorithms return the same route length as Dijkstra. Report query time and number of visited vertices. |
| N2 | On a full-city OSM graph (Hanoi or Ho Chi Minh City) and a DIMACS graph around **10^6 vertices**, CH preprocessing is under **15 minutes**, median query time is under **5 ms**, and query speed is at least **100×** one-way Dijkstra. The handout notes that this target calls for a C++ or Rust core. |
| N3 | Compare with OSRM on the same OSM data: route length, query time, and preprocessing time; explain differences such as vehicle profiles and turn restrictions. |
| N4 | Across **10^3 GTFS queries**, CSA/RAPTOR results match Dijkstra on the time-expanded graph. |

Benchmark reports must state hardware, compiler/runtime version, dataset version, graph size, preprocessing parameters, query generation method, warm-up policy, and whether timings include API/network overhead. Do not compare numbers measured under different conditions without explaining the difference.

## 8. Proposed architecture

A modular architecture keeps the graph engine independent of the map UI.

```text
                    ┌──────────────────────────┐
                    │    React map frontend    │
                    │ map · search · controls  │
                    │ route layers · explorer  │
                    └────────────┬─────────────┘
                                 │ HTTP / JSON
                    ┌────────────▼─────────────┐
                    │       FastAPI API        │
                    │ routing · graph · data  │
                    └────────────┬─────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                  │
     ┌────────▼────────┐ ┌───────▼────────┐ ┌──────▼─────────┐
     │ Graph builder   │ │ Routing engine │ │ Transit engine │
     │ OSM → graph     │ │ Dijkstra, A*,  │ │ GTFS, CSA or   │
     │ profiles/index  │ │ ALT, CH, Yen   │ │ RAPTOR         │
     └────────┬────────┘ └───────┬────────┘ └──────┬─────────┘
              │                  │                  │
     ┌────────▼──────────────────▼──────────────────▼────────┐
     │       OSM extracts · graph files · GTFS datasets       │
     └────────────────────────────────────────────────────────┘
```

### Candidate technology

| Layer | Candidate | Responsibility |
|---|---|---|
| Frontend | React + TypeScript | Map interaction, route controls, comparisons, visualizations |
| Map rendering | Leaflet (assignment suggestion) or MapLibre GL | Basemap and route layers |
| API | FastAPI | Routing endpoints, validation, dataset metadata |
| Initial graph tooling | OSMnx, GeoPandas, Shapely | OSM extraction, geometry processing, spatial operations |
| Routing core | Python initially; C++ or Rust for performance-critical algorithms | Explicit implementations and benchmarkable algorithms |
| Storage | Compact binary graph files; optionally PostgreSQL/PostGIS | Efficient graph loading and spatial metadata |
| Testing | pytest, property-based tests, frontend tests | Correctness, edge cases, API and UI behavior |
| CI | GitHub Actions | Linting, tests, reproducible checks |

These are proposed implementation choices, not a claim that the repository already contains these components. Libraries may support data handling and baselines; the coursework's core algorithms and proofs should remain identifiable as HolaRoute work.

## 9. Development roadmap

### Phase 0 — Data feasibility

- Define the VNU Hoa Lac study boundary.
- Query a small OSM extract and inspect tags, connectivity, and road/path coverage.
- Record gaps and decide what can be demonstrated reliably.
- Identify city-scale OSM, DIMACS, and GTFS evaluation data.

**Exit condition:** documented data coverage and a reproducible data acquisition plan.

### Phase 1 — Graph construction

- Parse OSM nodes and ways.
- Build directed edges, intersection connectivity, and edge attributes.
- Implement transport-profile filtering and compact graph serialization.
- Add graph statistics and validation checks.

**Exit condition:** a validated campus graph with documented provenance.

### Phase 2 — Baseline routing and interactive map

- Implement Dijkstra and A*.
- Add route distance/time calculation and path reconstruction.
- Build origin/destination selection and route rendering.
- Expose visited-vertex information for visualization.

**Exit condition:** reproducible campus routes and tests against a trusted baseline.

### Phase 3 — Accelerated shortest paths

- Implement bidirectional Dijkstra and ALT landmarks.
- Build Contraction Hierarchies preprocessing and query.
- Measure preprocessing cost, query latency, and visited vertices.

**Exit condition:** correctness agreement with Dijkstra and benchmark reports.

### Phase 4 — Dynamic costs and alternatives

- Add departure-time profiles and FIFO validation.
- Implement Yen's loopless (k)-shortest paths.
- Add route similarity filtering and avoid-area behavior.

**Exit condition:** tests for time-dependent edge cases and alternative-route correctness.

### Phase 5 — Public-transit routing

- Parse and validate GTFS tables.
- Implement CSA or RAPTOR.
- Compare earliest-arrival journeys with a time-expanded Dijkstra baseline.

**Exit condition:** GTFS query agreement and itinerary/transfer visualization.

### Phase 6 — Scale evaluation and final delivery

- Run the full-city OSM and DIMACS benchmark suite.
- Compare with OSRM on the same OSM dataset.
- Document hardware, methodology, results, and limitations.
- Polish the map UI and prepare the coursework demonstration.

**Exit condition:** assignment criteria are either demonstrated with reproducible evidence or explicitly reported as unmet, with reasons.

## 10. Testing strategy

- **Graph invariants:** valid vertex/edge references, directionality, nonnegative static weights, no accidental disconnected components caused by parsing.
- **Algorithm correctness:** compare Dijkstra, A*, bidirectional Dijkstra, ALT, and CH route costs on shared queries.
- **Heuristic tests:** verify A* consistency/admissibility assumptions for the selected profiles and units.
- **Time-dependent tests:** validate FIFO profiles and include a deliberately non-FIFO counterexample.
- **Alternative paths:** check looplessness, path validity, ordering, and similarity filtering.
- **Transit tests:** validate GTFS references and compare CSA/RAPTOR against time-expanded Dijkstra.
- **Integration tests:** API schemas, invalid coordinates, unreachable destinations, restricted areas, and profile-specific access.
- **Reproducibility:** deterministic query sets and machine-readable benchmark output.

## 11. Suggested repository structure

The structure below is a target layout and will evolve as implementation begins.

```text
HolaRoute/
├── README.md
├── docs/
│   ├── project-scope.md
│   ├── data-sources.md
│   ├── graph-model.md
│   ├── algorithm-proofs/
│   └── benchmark-methodology.md
├── data/
│   ├── raw/                 # downloaded data; normally not committed
│   ├── processed/           # generated graph artifacts; normally not committed
│   └── manifests/
├── engine/
│   ├── graph/
│   ├── shortest_path/
│   ├── preprocessing/
│   ├── time_dependent/
│   └── transit/
├── api/
├── web/
├── benchmarks/
├── tests/
└── scripts/
```

## 12. Responsible data use

- Give visible attribution to OpenStreetMap contributors where OSM data is displayed.
- Follow ODbL and source-specific licensing/redistribution requirements.
- Keep raw and generated datasets out of Git unless their size and license make committing appropriate.
- Do not present estimated travel times or experimental routes as authoritative navigation advice.
- Document synthetic, manually corrected, or incomplete data rather than presenting it as source data.

## 13. References

1. **Course handout:** *DANH SÁCH BÀI TẬP LỚN.pdf*, Discrete Mathematics, Vietnam Japan University — Topic 18, printed pp. 40–41.
2. **OpenStreetMap:** https://www.openstreetmap.org/
3. **OSMnx:** https://osmnx.readthedocs.io/
4. **DIMACS 9th Implementation Challenge:** https://www.diag.uniroma1.it/challenge9/
5. **OSRM:** https://project-osrm.org/
6. **GTFS reference:** https://gtfs.org/documentation/overview/
7. Geisberger et al. (2008), *Contraction Hierarchies: Faster and Simpler Hierarchical Routing in Road Networks*.
8. Delling, Pajor, and Werneck (2015), *Round-Based Public Transit Routing*.
9. Dibbelt et al. (2018), *Connection Scan Algorithm*.
10. Yen (1971), *Finding the K Shortest Loopless Paths in a Network*.

---

**HolaRoute is intended to make the algorithms inspectable:** the map is the interface, but graph modeling, correctness proofs, and reproducible performance evaluation are the core of the project.
