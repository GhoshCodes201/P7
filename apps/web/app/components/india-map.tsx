"use client";

import type { Map as MapLibreMap } from "maplibre-gl";
import { useEffect, useRef } from "react";

export function IndiaMap() {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let map: MapLibreMap | undefined;
    let cancelled = false;

    void (async () => {
      const maplibregl = await import("maplibre-gl");
      if (cancelled || !containerRef.current) return;

      map = new maplibregl.Map({
        container: containerRef.current,
        style: "https://tiles.openfreemap.org/styles/liberty",
        center: [78.9629, 22.5937],
        zoom: 3.8,
        attributionControl: { compact: true },
      });

      map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "top-right");
      map.addControl(
        new maplibregl.GeolocateControl({
          trackUserLocation: true,
          showAccuracyCircle: true,
        }),
        "top-right",
      );
      map.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");
    })();

    return () => {
      cancelled = true;
      map?.remove();
    };
  }, []);

  return (
    <div
      ref={containerRef}
      className="h-full w-full"
      role="application"
      aria-label="Interactive map of India"
    />
  );
}
