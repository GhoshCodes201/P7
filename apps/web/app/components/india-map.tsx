"use client";

import type { Map as MapLibreMap, Marker } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";

type Maplibre = typeof import("maplibre-gl");

export interface MapPoint {
  id: string;
  lat: number;
  lon: number;
  title: string;
  subtitle?: string;
}

interface IndiaMapProps {
  points?: MapPoint[];
  selectedId?: string | null;
  onSelect?: (point: MapPoint) => void;
}

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (character) => {
    switch (character) {
      case "&":
        return "&amp;";
      case "<":
        return "&lt;";
      case ">":
        return "&gt;";
      case '"':
        return "&quot;";
      default:
        return "&#39;";
    }
  });
}

export function IndiaMap({ points = [], selectedId = null, onSelect }: IndiaMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const maplibreglRef = useRef<Maplibre | null>(null);
  const markersRef = useRef<Marker[]>([]);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let map: MapLibreMap | undefined;

    void (async () => {
      const maplibregl = await import("maplibre-gl");
      if (cancelled || !containerRef.current) return;

      maplibreglRef.current = maplibregl;
      map = new maplibregl.Map({
        container: containerRef.current,
        style: "https://tiles.openfreemap.org/styles/liberty",
        center: [78.9629, 22.5937],
        zoom: 3.8,
        attributionControl: { compact: true },
      });

      map.addControl(
        new maplibregl.NavigationControl({ visualizePitch: true }),
        "top-right",
      );
      map.addControl(
        new maplibregl.GeolocateControl({
          trackUserLocation: true,
          showAccuracyCircle: true,
        }),
        "top-right",
      );
      map.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");
      map.on("load", () => {
        if (!cancelled) setReady(true);
      });
      mapRef.current = map;
    })();

    return () => {
      cancelled = true;
      mapRef.current?.remove();
      mapRef.current = null;
      maplibreglRef.current = null;
      markersRef.current = [];
      setReady(false);
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const maplibregl = maplibreglRef.current;
    if (!ready || !map || !maplibregl || !containerRef.current) return;

    for (const marker of markersRef.current) marker.remove();
    markersRef.current = [];

    for (const point of points) {
      const marker = new maplibregl.Marker({
        color: point.id === selectedId ? "#b45309" : "#1f6feb",
      })
        .setLngLat([point.lon, point.lat])
        .addTo(map);

      marker.setPopup(
        new maplibregl.Popup({ offset: 14 }).setHTML(
          `<strong>${escapeHtml(point.title)}</strong>${
            point.subtitle
              ? `<br><span style="font-size:12px;opacity:.8">${escapeHtml(point.subtitle)}</span>`
              : ""
          }`,
        ),
      );
      marker.on("click", () => onSelect?.(point));
      markersRef.current.push(marker);
    }

    const selected = points.find((point) => point.id === selectedId);
    if (selected) {
      map.flyTo({
        center: [selected.lon, selected.lat],
        zoom: Math.max(map.getZoom(), 6),
        essential: true,
      });
    }
  }, [ready, points, selectedId, onSelect]);

  return (
    <div
      ref={containerRef}
      className="h-full w-full"
      role="application"
      aria-label="Interactive map of India"
    />
  );
}