import { lazy, Suspense, useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowUpDown,
  Bus,
  Car,
  ChevronDown,
  ChevronUp,
  Clock,
  Crosshair,
  Footprints,
  Info,
  MapPin,
  Navigation,
  Route as RouteIcon,
  Search,
  X,
} from "lucide-react";
import {
  getMetadata,
  postRoute,
  postTransit,
  searchPOIs,
  type Coord,
  type MetadataResponse,
  type Objective,
  type POIItem,
  type RouteAPIResponse,
  type TransitAPIResponse,
  type UIMode,
} from "./api";
const MapView = lazy(() => import("./MapView").then((m) => ({ default: m.MapView })));

function nowLocalDateTime(): string {
  const now = new Date();
  const local = new Date(now.getTime() - now.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
}

const USER_TIMEZONE = Intl.DateTimeFormat().resolvedOptions().timeZone;

function formatWarning(raw: string): string {
  if (raw.startsWith("virtual_snap_to_endpoint:")) {
    return "Đã gắn điểm vào nút đường gần nhất.";
  }
  return raw;
}

const MODE_LABELS: { id: UIMode; label: string; icon: typeof Footprints }[] = [
  { id: "foot", label: "Đi bộ", icon: Footprints },
  { id: "motorcycle", label: "Xe máy", icon: Navigation },
  { id: "motorcar", label: "Ô tô", icon: Car },
  { id: "transit", label: "Xe buýt", icon: Bus },
];

function formatDistance(meters: number): string {
  return meters >= 1000 ? `${(meters / 1000).toFixed(2)} km` : `${Math.round(meters)} m`;
}

function formatDuration(seconds: number): string {
  const mins = Math.max(1, Math.round(seconds / 60));
  return `${mins} phút (ước tính)`;
}

function formatCoord(c: Coord): string {
  return `${c.lat.toFixed(5)}, ${c.lon.toFixed(5)}`;
}

export function App() {
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null);
  const [pois, setPois] = useState<POIItem[]>([]);
  const [origin, setOrigin] = useState<Coord | null>(null);
  const [destination, setDestination] = useState<Coord | null>(null);
  const [originLabel, setOriginLabel] = useState("");
  const [destLabel, setDestLabel] = useState("");
  const [activeField, setActiveField] = useState<"origin" | "destination" | null>(null);
  const [suggestions, setSuggestions] = useState<POIItem[]>([]);
  const [picking, setPicking] = useState<"origin" | "destination" | null>(null);

  const [mode, setMode] = useState<UIMode>("foot");
  const [objective, setObjective] = useState<Objective>("shortest");
  const [departureTime, setDepartureTime] = useState<string>(() => nowLocalDateTime());
  const [alternatives, setAlternatives] = useState(1);
  const [showOptions, setShowOptions] = useState(false);

  const [loading, setLoading] = useState(false);
  const [networkError, setNetworkError] = useState<string | null>(null);
  const [routeResult, setRouteResult] = useState<RouteAPIResponse | null>(null);
  const [transitResult, setTransitResult] = useState<TransitAPIResponse | null>(null);
  const [mobileOpen, setMobileOpen] = useState(true);

  const queryAbortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    const ctrl = new AbortController();
    getMetadata(ctrl.signal).then(setMetadata).catch(() => setMetadata(null));
    searchPOIs("", 50, ctrl.signal, 0)
      .then(async (first) => {
        const all = [...first.items];
        let offset = all.length;
        while (offset < first.total) {
          const next = await searchPOIs("", 50, ctrl.signal, offset);
          if (next.items.length === 0) break;
          all.push(...next.items);
          offset = all.length;
        }
        setPois(all);
      })
      .catch(() => setPois([]));
    return () => ctrl.abort();
  }, []);

  useEffect(() => {
    if (!activeField) return;
    const q = (activeField === "origin" ? originLabel : destLabel).trim();
    if (!q) {
      // Show diverse named landmarks first instead of repeated BUS 71 rows.
      const seen = new Set<string>();
      const rank = (p: POIItem) => {
        if (p.category.includes("Công trình")) return 0;
        if (p.name.includes("Quốc phòng") || p.name.includes("HT")) return 1;
        if (p.category.includes("Thể chất")) return 2;
        if (p.category.includes("OSM")) return 3;
        return 4;
      };
      const picked: POIItem[] = [];
      for (const p of [...pois].sort((a, b) => rank(a) - rank(b))) {
        if (seen.has(p.name)) continue;
        seen.add(p.name);
        picked.push(p);
      }
      setSuggestions(picked);
      return;
    }
    const ctrl = new AbortController();
    const timer = window.setTimeout(() => {
      searchPOIs(q, 50, ctrl.signal)
        .then((res) => {
          const seen = new Set<string>();
          const unique: POIItem[] = [];
          for (const item of res.items) {
            const key = `${item.name}|${item.category}`;
            if (seen.has(key)) continue;
            seen.add(key);
            unique.push(item);
            if (unique.length >= 20) break;
          }
          setSuggestions(unique);
        })
        .catch(() => setSuggestions([]));
    }, 150);
    return () => {
      window.clearTimeout(timer);
      ctrl.abort();
    };
  }, [activeField, originLabel, destLabel, pois]);

  useEffect(() => {
    return () => {
      queryAbortRef.current?.abort();
    };
  }, []);

  function selectPOIFor(field: "origin" | "destination", poi: POIItem) {
    const coord = { lon: poi.lon, lat: poi.lat };
    if (field === "origin") {
      setOrigin(coord);
      setOriginLabel(poi.name);
    } else {
      setDestination(coord);
      setDestLabel(poi.name);
    }
    setActiveField(null);
    setPicking(null);
  }

  function handlePickCoord(coord: Coord) {
    if (!picking) return;
    if (picking === "origin") {
      setOrigin(coord);
      setOriginLabel(formatCoord(coord));
    } else {
      setDestination(coord);
      setDestLabel(formatCoord(coord));
    }
    setPicking(null);
  }

  function handlePickPOI(poi: POIItem) {
    if (picking === "destination" || (!picking && origin && !destination)) {
      selectPOIFor("destination", poi);
    } else {
      selectPOIFor("origin", poi);
    }
  }

  function handleSwap() {
    setOrigin(destination);
    setDestination(origin);
    setOriginLabel(destLabel);
    setDestLabel(originLabel);
  }

  async function handleSubmit() {
    if (mode !== "transit" && (!origin || !destination)) return;
    if (mode === "transit" && (!originLabel.trim() || !destLabel.trim())) return;

    queryAbortRef.current?.abort();
    const ctrl = new AbortController();
    queryAbortRef.current = ctrl;

    setLoading(true);
    setNetworkError(null);
    setRouteResult(null);
    setTransitResult(null);

    try {
      if (mode === "transit") {
        const res = await postTransit(
          {
            source: originLabel.trim(),
            target: destLabel.trim(),
            departure_time: `${departureTime}:00`,
          },
          ctrl.signal,
        );
        setTransitResult(res);
      } else {
        const algo =
          alternatives > 1
            ? "yen"
            : objective === "fastest"
              ? "time_dependent"
              : "dijkstra";
        const res = await postRoute(
          {
            origin: origin!,
            destination: destination!,
            mode,
            objective,
            algorithm: algo,
            max_snap_m: 200,
            departure_time: `${departureTime}:00`,
            k: alternatives,
          },
          ctrl.signal,
        );
        setRouteResult(res);
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setNetworkError("Không kết nối được API định tuyến (kiểm tra uvicorn tại 127.0.0.1:8000).");
    } finally {
      if (queryAbortRef.current === ctrl) setLoading(false);
    }
  }

  const modeCoverage = metadata?.modes.find((m) => m.mode === mode);
  const canSearch =
    mode === "transit"
      ? Boolean(originLabel.trim() && destLabel.trim())
      : Boolean(origin && destination);

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileOpen ? "is-open" : "is-collapsed"}`} aria-label="Bảng tìm đường">
        <header className="brand-header">
          <div className="brand-identity">
            <img src="/holaroute-mark.svg" alt="" width={36} height={36} className="brand-logo" />
            <div>
              <h1 className="brand-title">HolaRoute</h1>
              <p className="brand-sub">ĐHQGHN tại Hòa Lạc</p>
            </div>
          </div>
          <button
            type="button"
            className="mobile-toggle"
            onClick={() => setMobileOpen((v) => !v)}
            aria-expanded={mobileOpen}
            aria-label={mobileOpen ? "Thu gọn bảng" : "Mở bảng tìm đường"}
          >
            {mobileOpen ? <ChevronDown size={18} /> : <ChevronUp size={18} />}
          </button>
        </header>

        <div className="panel-body">
          <div className="mode-grid" role="tablist" aria-label="Phương tiện">
            {MODE_LABELS.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                type="button"
                role="tab"
                aria-selected={mode === id}
                className={`mode-btn ${mode === id ? "is-active" : ""}`}
                onClick={() => {
                  setMode(id);
                  setRouteResult(null);
                  setTransitResult(null);
                }}
              >
                <Icon size={16} aria-hidden="true" />
                <span>{label}</span>
              </button>
            ))}
          </div>

          {mode !== "transit" && (
            <div className="objective-row" role="group" aria-label="Mục tiêu tối ưu">
              <button
                type="button"
                className={`obj-btn ${objective === "shortest" ? "is-active" : ""}`}
                onClick={() => setObjective("shortest")}
              >
                <RouteIcon size={14} aria-hidden="true" /> Ngắn nhất
              </button>
              <button
                type="button"
                className={`obj-btn ${objective === "fastest" ? "is-active" : ""}`}
                onClick={() => setObjective("fastest")}
              >
                <Clock size={14} aria-hidden="true" /> Nhanh nhất (ước tính)
              </button>
            </div>
          )}

          <div className="inputs-stack">
            <div className="input-row">
              <label className="sr-only" htmlFor="origin-input">Điểm đi</label>
              <MapPin size={16} className="pin-origin" aria-hidden="true" />
              <input
                id="origin-input"
                type="text"
                value={originLabel}
                placeholder={picking === "origin" ? "Click trên bản đồ..." : "Chọn điểm đi hoặc tìm POI"}
                onFocus={() => setActiveField("origin")}
                onChange={(e) => {
                  setOriginLabel(e.target.value);
                  setOrigin(null);
                }}
              />
              {originLabel && (
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Xóa điểm đi"
                  onClick={() => {
                    setOrigin(null);
                    setOriginLabel("");
                  }}
                >
                  <X size={14} />
                </button>
              )}
              <button
                type="button"
                className={`icon-btn ${picking === "origin" ? "is-armed" : ""}`}
                title="Chọn điểm đi trên bản đồ"
                aria-label="Chọn điểm đi trên bản đồ"
                onClick={() => setPicking(picking === "origin" ? null : "origin")}
              >
                <Crosshair size={15} />
              </button>
            </div>

            <div className="input-row">
              <label className="sr-only" htmlFor="dest-input">Điểm đến</label>
              <MapPin size={16} className="pin-dest" aria-hidden="true" />
              <input
                id="dest-input"
                type="text"
                value={destLabel}
                placeholder={picking === "destination" ? "Click trên bản đồ..." : "Chọn điểm đến hoặc tìm POI"}
                onFocus={() => setActiveField("destination")}
                onChange={(e) => {
                  setDestLabel(e.target.value);
                  setDestination(null);
                }}
              />
              {destLabel && (
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Xóa điểm đến"
                  onClick={() => {
                    setDestination(null);
                    setDestLabel("");
                  }}
                >
                  <X size={14} />
                </button>
              )}
              <button
                type="button"
                className={`icon-btn ${picking === "destination" ? "is-armed" : ""}`}
                title="Chọn điểm đến trên bản đồ"
                aria-label="Chọn điểm đến trên bản đồ"
                onClick={() => setPicking(picking === "destination" ? null : "destination")}
              >
                <Crosshair size={15} />
              </button>
            </div>

            <button
              type="button"
              className="swap-btn"
              onClick={handleSwap}
              aria-label="Đổi điểm đi và điểm đến"
            >
              <ArrowUpDown size={14} /> Đổi chiều
            </button>

            {activeField && suggestions.length > 0 && (
              <ul className="suggestions" role="listbox" aria-label="Gợi ý POI">
                {suggestions.map((poi) => (
                  <li key={poi.id}>
                    <button
                      type="button"
                      className="suggestion-item"
                      onClick={() => selectPOIFor(activeField, poi)}
                    >
                      <span className="suggestion-name">{poi.name}</span>
                      <span className="suggestion-cat">
                        {poi.category} · {poi.lat.toFixed(4)}, {poi.lon.toFixed(4)}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <button
            type="button"
            className="options-toggle"
            onClick={() => setShowOptions((v) => !v)}
            aria-expanded={showOptions}
          >
            <span>Tùy chọn giờ đi & tuyến thay thế</span>
            {showOptions ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
          </button>

          {showOptions && (
            <div className="options-box">
              <label className="field-label">
                Giờ khởi hành (F5/F7 · {USER_TIMEZONE})
                <input
                  type="datetime-local"
                  value={departureTime}
                  onChange={(e) => setDepartureTime(e.target.value)}
                />
              </label>
              {mode !== "transit" && (
                <label className="field-label">
                  Số tuyến thay thế (F6: 1–5)
                  <input
                    type="number"
                    min={1}
                    max={5}
                    value={alternatives}
                    onChange={(e) => setAlternatives(Math.max(1, Math.min(5, Number(e.target.value) || 1)))}
                  />
                </label>
              )}
            </div>
          )}

          <button
            type="button"
            className="primary-btn"
            disabled={!canSearch || loading}
            onClick={handleSubmit}
          >
            <Search size={16} aria-hidden="true" />
            <span>{loading ? "Đang tính tuyến..." : "Tìm đường"}</span>
          </button>

          {mode !== "transit" && modeCoverage?.status === "ok_osm_heuristic_demo" && (
            <div className="notice notice-warning" role="status">
              <AlertTriangle size={16} aria-hidden="true" />
              <div>
                <strong>Chế độ demo (OSM highway default)</strong>
                <p>
                  Tuyến minh họa suy từ thẻ <code>highway=</code> OSM (đã loại <code>construction</code>/<code>proposed</code>), <strong>chưa xác minh thực địa E2/VNU</strong>.
                </p>
              </div>
            </div>
          )}

          {modeCoverage && !modeCoverage.routable && (
            <div className="notice notice-warning" role="status">
              <AlertTriangle size={16} aria-hidden="true" />
              <div>
                <strong>Chưa bật quyền lưu thông ({modeCoverage.status})</strong>
                <p>
                  Toàn bộ đoạn đường Hòa Lạc đang giữ <code>unknown</code> (fail-closed) chờ xác minh E2/VNU. API sẽ trả <code>no_allowed_edges</code> thay vì vẽ tuyến giả.
                </p>
              </div>
            </div>
          )}

          {loading && (
            <div className="skeleton-stack" aria-live="polite" aria-busy="true">
              <div className="skeleton-line" />
              <div className="skeleton-line short" />
            </div>
          )}

          {networkError && (
            <div className="notice notice-error" role="alert">
              <AlertTriangle size={16} aria-hidden="true" />
              <div>
                <strong>Lỗi kết nối API</strong>
                <p>{networkError}</p>
                <button type="button" className="retry-btn" onClick={handleSubmit}>
                  Thử lại
                </button>
              </div>
            </div>
          )}

          {routeResult && routeResult.status !== "ok" && (
            <div className="notice notice-warning" role="status">
              <Info size={16} aria-hidden="true" />
              <div>
                <strong>Trạng thái: {routeResult.status}</strong>
                <p>
                  {routeResult.message} (mã: <code>{routeResult.reason || "none"}</code>)
                </p>
              </div>
            </div>
          )}

          {routeResult && routeResult.status === "ok" && routeResult.routes.length > 0 && (
            <div className="results-list" aria-live="polite">
              {routeResult.routes.map((r, i) => (
                <div key={i} className="result-row">
                  <div className="result-head">
                    <span className="result-title">{i === 0 ? "Tuyến chính" : `Tuyến thay thế ${i}`}</span>
                    <span className="result-metric tabular">{formatDistance(r.distance_m)}</span>
                  </div>
                  <p className="result-eta tabular">{formatDuration(r.estimated_time_s)}</p>
                </div>
              ))}
              {routeResult.warnings.length > 0 && (
                <ul className="warnings-list">
                  {routeResult.warnings.map((w, idx) => (
                    <li key={idx} title={w}>{formatWarning(w)}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {transitResult && (
            <div className="notice notice-info" role="status">
              <Bus size={16} aria-hidden="true" />
              <div>
                <strong>Xe buýt: {transitResult.status}</strong>
                <p>
                  {transitResult.found
                    ? `Đến sau ${Math.round((transitResult.journey?.travel_time_s ?? 0) / 60)} phút.`
                    : transitResult.warnings[0] || "Chưa có dữ liệu GTFS khả dụng."}
                </p>
              </div>
            </div>
          )}

          <footer className="meta-footer">
            {metadata ? (
              <span>
                Dữ liệu: <code>{metadata.snapshot_id}</code> · {metadata.pois_count} POI
              </span>
            ) : (
              <span>Đang chờ kết nối `/api/metadata`</span>
            )}
          </footer>
        </div>
      </aside>

      <Suspense fallback={<div className="map-loading-fallback" aria-live="polite">Đang tải bản đồ ĐHQGHN Hòa Lạc…</div>}>
        <MapView
          pois={pois}
          origin={origin}
          destination={destination}
          routes={
            routeResult?.status === "ok"
              ? routeResult.routes
              : transitResult?.found && transitResult.journey?.geometry
                ? [
                    {
                      nodes: transitResult.journey.stops,
                      edges: [],
                      cost: transitResult.journey.travel_time_s ?? 0,
                      cost_unit: "s",
                      distance_m: 0,
                      estimated_time_s: transitResult.journey.travel_time_s ?? 0,
                      geometry: transitResult.journey.geometry,
                      objective: "fastest",
                    },
                  ]
                : []
          }
          picking={picking}
          onPickCoord={handlePickCoord}
          onPickPOI={handlePickPOI}
        />
      </Suspense>
    </div>
  );
}
