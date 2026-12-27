export type RoadMode = "foot" | "motorcycle" | "motorcar";
export type UIMode = RoadMode | "transit";
export type Objective = "shortest" | "fastest";
export type AlgorithmName =
  | "dijkstra"
  | "astar"
  | "bidirectional"
  | "alt"
  | "ch"
  | "yen"
  | "time_dependent";

export interface AvoidArea {
  type: "Polygon";
  coordinates: number[][][];
}

export interface SearchTraceVertex {
  node_id: string;
  phase: string;
  order: number;
  lon: number | null;
  lat: number | null;
}

export interface SearchTraceResponse {
  algorithm: string;
  objective: string;
  expanded: SearchTraceVertex[];
  settled: SearchTraceVertex[];
}

export interface Coord {
  lon: number;
  lat: number;
}

export interface POIItem {
  id: string;
  name: string;
  category: string;
  lon: number;
  lat: number;
  source: string;
  evidence_status: string;
}

export interface ModeCoverage {
  mode: RoadMode;
  allowed_edges: number;
  routable: boolean;
  status: string;
}

export interface MetadataResponse {
  dataset_id: string;
  snapshot_id: string;
  schema_version: string;
  coverage: string;
  modes: ModeCoverage[];
  pois_count: number;
  limitations: string[];
}

export interface POISearchResponse {
  query: string;
  total: number;
  offset: number;
  limit: number;
  items: POIItem[];
}

export interface RouteItem {
  nodes: string[];
  edges: string[];
  edge_details?: Record<string, unknown>[];
  cost: number;
  cost_unit: string;
  distance_m: number;
  estimated_time_s: number;
  geometry: {
    type: "LineString";
    coordinates: [number, number][];
  } | null;
  objective: Objective;
}

export interface RouteAPIResponse {
  request_id: string;
  status: string;
  reason: string;
  message: string;
  algorithm: string;
  graph_version: string;
  snapshot_id: string;
  schema_version: string;
  routes: RouteItem[];
  search_stats: Record<string, number | null>;
  search_trace: SearchTraceResponse | null;
  warnings: string[];
  assumptions: string[];
  timing_ms: Record<string, number>;
}

export interface TransitAPIResponse {
  request_id: string;
  status: string;
  reason: string;
  found: boolean;
  journey: {
    found: boolean;
    arrival_sec: number | null;
    travel_time_s: number | null;
    stops: string[];
    geometry?: {
      type: "LineString";
      coordinates: [number, number][];
    } | null;
    legs: {
      kind: string;
      from_stop: string;
      to_stop: string;
      departure_sec: number;
      arrival_sec: number;
      route_id: string;
      trip_id: string;
    }[];
  } | null;
  warnings: string[];
}

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, "") || "/api";

async function fetchJSON<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export function getMetadata(signal?: AbortSignal): Promise<MetadataResponse> {
  return fetchJSON<MetadataResponse>("/metadata", { signal });
}

export function searchPOIs(
  q: string,
  limit = 50,
  signal?: AbortSignal,
  offset = 0,
): Promise<POISearchResponse> {
  const params = new URLSearchParams({ q, limit: String(limit), offset: String(offset) });
  return fetchJSON<POISearchResponse>(`/pois/search?${params.toString()}`, { signal });
}

export function postRoute(
  body: {
    origin: Coord;
    destination: Coord;
    mode: RoadMode;
    objective: Objective;
    algorithm: AlgorithmName;
    departure_time?: string | null;
    k?: number;
    max_overlap?: number | null;
    avoid_area?: AvoidArea | null;
    max_snap_m?: number;
  },
  signal?: AbortSignal,
): Promise<RouteAPIResponse> {
  return fetchJSON<RouteAPIResponse>("/route", {
    method: "POST",
    body: JSON.stringify(body),
    signal,
  });
}

export function postTransit(
  body: {
    source: string;
    target: string;
    departure_time: string;
    service_date?: string;
  },
  signal?: AbortSignal,
): Promise<TransitAPIResponse> {
  return fetchJSON<TransitAPIResponse>("/transit", {
    method: "POST",
    body: JSON.stringify(body),
    signal,
  });
}
