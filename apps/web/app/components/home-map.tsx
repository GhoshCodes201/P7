"use client";

import { useEffect, useState } from "react";

import { getDestinations } from "../lib/api";
import { IndiaMap, type MapPoint } from "./india-map";

export function HomeMap() {
  const [points, setPoints] = useState<MapPoint[]>([]);

  useEffect(() => {
    let cancelled = false;

    getDestinations(100)
      .then((destinations) => {
        if (cancelled) return;
        setPoints(
          destinations
            .filter(
              (destination) =>
                destination.lat !== null && destination.lon !== null,
            )
            .map((destination) => ({
              id: destination.slug,
              lat: destination.lat as number,
              lon: destination.lon as number,
              title: destination.name,
              subtitle: destination.state ?? destination.kind,
            })),
        );
      })
      .catch(() => {
        // The basemap still renders if the API is unavailable.
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return <IndiaMap points={points} />;
}