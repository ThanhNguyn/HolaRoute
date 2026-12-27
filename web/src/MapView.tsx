import { useEffect, useRef, useState } from "react";
import {
  AttributionControl,
  Map as MapLibreMap,
  Marker,
  NavigationControl,
  setWorkerUrl,
  type GeoJSONSource,
  type MapLayerMouseEvent,
  type MapMouseEvent,
} from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import "maplibre-gl/dist/maplibre-gl.css";
import type { Coord, POIItem, RouteItem } from "./api";

setWorkerUrl(workerUrl);

const HOA_LAC_CENTER: [number, number] = [105.503, 21.0065];
const HOA_LAC_BOUNDS: [[number, number], [number, number]] = [
  [105.483, 20.990],
  [105.523, 21.023],
];

interface MapViewProps {
  pois: POIItem[];
  origin: Coord | null;
  destination: Coord | null;
  routes: RouteItem[];
  picking: "origin" | "destination" | null;
  onPickCoord: (coord: Coord) => void;
  onPickPOI: (poi: POIItem) => void;
}

export function MapView({
  pois,
  origin,
  destination,
  routes,
  picking,
  onPickCoord,
  onPickPOI,
}: MapViewProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const originMarkerRef = useRef<Marker | null>(null);
  const destMarkerRef = useRef<Marker | null>(null);
  const pickingRef = useRef(picking);
  const onPickCoordRef = useRef(onPickCoord);
  const onPickPOIRef = useRef(onPickPOI);
  const [basemap, setBasemap] = useState<"vector" | "satellite">("vector");

  pickingRef.current = picking;
  onPickCoordRef.current = onPickCoord;
  onPickPOIRef.current = onPickPOI;

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = new MapLibreMap({
      container: containerRef.current,
      center: HOA_LAC_CENTER,
      zoom: 14,
      minZoom: 11,
      maxZoom: 19,
      attributionControl: false,
      style: "https://tiles.openfreemap.org/styles/bright",
    });

    map.addControl(new NavigationControl({ showCompass: false }), "bottom-right");
    map.addControl(new AttributionControl({ compact: false }), "bottom-right");

    map.on("load", () => {
      map.addSource("esri-imagery", {
        type: "raster",
        tiles: [
          "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        ],
        tileSize: 256,
        maxzoom: 19,
        attribution: "Imagery © Esri, Maxar, Earthstar Geographics",
      });
      map.addLayer({
        id: "esri-imagery-layer",
        type: "raster",
        source: "esri-imagery",
        layout: { visibility: "none" },
      });

      map.addSource("boundary", {
        type: "geojson",
        data: "/hoa-lac-study-area.geojson",
      });
      map.addLayer({
        id: "boundary-fill",
        type: "fill",
        source: "boundary",
        paint: {
          "fill-color": "#0f6b4b",
          "fill-opacity": 0.05,
        },
      });
      map.addLayer({
        id: "boundary-line",
        type: "line",
        source: "boundary",
        paint: {
          "line-color": "#0f6b4b",
          "line-width": 2,
          "line-dasharray": [3, 2],
        },
      });

      map.addSource("overture-buildings", {
        type: "geojson",
        data: "/overture-buildings.geojson",
      });
      map.addLayer({
        id: "overture-buildings-fill",
        type: "fill",
        source: "overture-buildings",
        minzoom: 13,
        paint: {
          "fill-color": "#d8d3c8",
          "fill-opacity": 0.55,
        },
      });
      map.addLayer({
        id: "overture-buildings-outline",
        type: "line",
        source: "overture-buildings",
        minzoom: 14,
        paint: {
          "line-color": "#c2bbb0",
          "line-width": 0.6,
        },
      });

      map.addSource("pois", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
      });
      map.addLayer({
        id: "pois-circle",
        type: "circle",
        source: "pois",
        paint: {
          "circle-radius": 5,
          "circle-color": "#0f6b4b",
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#ffffff",
        },
      });

      map.addSource("routes", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
      });
      map.addLayer({
        id: "routes-alt",
        type: "line",
        source: "routes",
        filter: [">", ["get", "rank"], 0],
        paint: {
          "line-color": "#64748b",
          "line-width": 4,
          "line-opacity": 0.75,
        },
      });
      map.addLayer({
        id: "routes-primary",
        type: "line",
        source: "routes",
        filter: ["==", ["get", "rank"], 0],
        paint: {
          "line-color": "#0f6b4b",
          "line-width": 5,
          "line-opacity": 0.95,
        },
      });

      map.fitBounds(HOA_LAC_BOUNDS, { padding: 48, duration: 0 });

      map.on("mouseenter", "pois-circle", () => {
        map.getCanvas().style.cursor = "pointer";
      });
      map.on("mouseleave", "pois-circle", () => {
        map.getCanvas().style.cursor = pickingRef.current ? "crosshair" : "";
      });
      map.on("click", "pois-circle", (e: MapLayerMouseEvent) => {
        const feat = e.features?.[0];
        if (!feat || !feat.properties) return;
        const p = feat.properties;
        const coords = (feat.geometry as GeoJSON.Point).coordinates;
        onPickPOIRef.current({
          id: String(p.id),
          name: String(p.name),
          category: String(p.category),
          lon: coords[0],
          lat: coords[1],
          source: String(p.source),
          evidence_status: String(p.evidence_status),
        });
      });
    });

    map.on("click", (e: MapMouseEvent) => {
      if (!pickingRef.current) return;
      onPickCoordRef.current({
        lon: Number(e.lngLat.lng.toFixed(6)),
        lat: Number(e.lngLat.lat.toFixed(6)),
      });
    });

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    map.getCanvas().style.cursor = picking ? "crosshair" : "";
  }, [picking]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const apply = () => {
      const src = map.getSource("pois") as GeoJSONSource | undefined;
      if (!src) return;
      src.setData({
        type: "FeatureCollection",
        features: pois.map((p) => ({
          type: "Feature",
          geometry: { type: "Point", coordinates: [p.lon, p.lat] },
          properties: {
            id: p.id,
            name: p.name,
            category: p.category,
            source: p.source,
            evidence_status: p.evidence_status,
          },
        })),
      });
    };
    if (map.isStyleLoaded()) apply();
    else map.once("load", apply);
  }, [pois]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const apply = () => {
      const src = map.getSource("routes") as GeoJSONSource | undefined;
      if (!src) return;
      const features = routes
        .filter((r) => r.geometry && r.geometry.coordinates.length >= 2)
        .map((r, rank) => ({
          type: "Feature" as const,
          geometry: r.geometry as GeoJSON.LineString,
          properties: { rank },
        }));
      src.setData({ type: "FeatureCollection", features });
    };
    if (map.isStyleLoaded()) apply();
    else map.once("load", apply);
  }, [routes]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (origin) {
      if (!originMarkerRef.current) {
        originMarkerRef.current = new Marker({ color: "#0f6b4b" })
          .setLngLat([origin.lon, origin.lat])
          .addTo(map);
      } else {
        originMarkerRef.current.setLngLat([origin.lon, origin.lat]);
      }
    } else if (originMarkerRef.current) {
      originMarkerRef.current.remove();
      originMarkerRef.current = null;
    }
  }, [origin]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const apply = () => {
      if (map.getLayer("esri-imagery-layer")) {
        map.setLayoutProperty(
          "esri-imagery-layer",
          "visibility",
          basemap === "satellite" ? "visible" : "none",
        );
      }
      if (map.getLayer("overture-buildings-fill")) {
        map.setPaintProperty(
          "overture-buildings-fill",
          "fill-opacity",
          basemap === "satellite" ? 0.12 : 0.55,
        );
      }
    };
    if (map.isStyleLoaded()) apply();
    else map.once("load", apply);
  }, [basemap]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (destination) {
      if (!destMarkerRef.current) {
        destMarkerRef.current = new Marker({ color: "#b91c1c" })
          .setLngLat([destination.lon, destination.lat])
          .addTo(map);
      } else {
        destMarkerRef.current.setLngLat([destination.lon, destination.lat]);
      }
    } else if (destMarkerRef.current) {
      destMarkerRef.current.remove();
      destMarkerRef.current = null;
    }
  }, [destination]);

  return (
    <div className="map-stage">
      <div ref={containerRef} className="map-canvas" aria-label="Bản đồ khu đô thị ĐHQGHN Hòa Lạc" />
      <button
        type="button"
        onClick={() => setBasemap((b) => (b === "vector" ? "satellite" : "vector"))}
        style={{
          position: "absolute",
          top: 12,
          right: 12,
          zIndex: 10,
          padding: "6px 12px",
          borderRadius: 8,
          border: "1px solid #cbd5e1",
          background: basemap === "satellite" ? "#0f6b4b" : "#ffffff",
          color: basemap === "satellite" ? "#ffffff" : "#0f172a",
          fontSize: 13,
          fontWeight: 600,
          cursor: "pointer",
          boxShadow: "0 1px 4px rgba(15, 23, 42, 0.14)",
        }}
        aria-pressed={basemap === "satellite"}
      >
        {basemap === "satellite" ? "Bản đồ nền" : "Vệ tinh (Esri)"}
      </button>
      <div className="map-legend" aria-label="Chú giải lớp bản đồ">
        <span className="legend-item">
          <span className="legend-swatch legend-boundary" /> Phạm vi nghiên cứu tham chiếu (RG 1000 ha; không phải ranh giới pháp lý)
        </span>
        <span className="legend-item">
          <span className="legend-swatch legend-poi" /> POI ({pois.length})
        </span>
        <span className="legend-item" title="Overture Maps 2026-12-16.0 (Google Open Buildings + Microsoft ML, ODbL/CC BY 4.0)">
          <span className="legend-swatch" style={{ background: "#d8d3c8", border: "1px solid #c2bbb0" }} /> Công trình bổ sung (Overture)
        </span>
        {routes.length > 0 && (
          <span className="legend-item">
            <span className="legend-swatch legend-route" /> Tuyến từ API
          </span>
        )}
      </div>
    </div>
  );
}
