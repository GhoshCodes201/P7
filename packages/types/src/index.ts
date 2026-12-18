export type PlaceSource = "destination" | "osm" | "wikivoyage" | "wikipedia";

export interface Destination {
  id: number;
  slug: string;
  name: string;
  kind: string;
  state: string | null;
  summary: string | null;
  lat: number | null;
  lon: number | null;
}

export interface GuideSummary {
  id: number;
  slug: string;
  title: string;
  published_at: string | null;
}

export interface DestinationDetail extends Destination {
  guides: GuideSummary[];
}

export interface GuideDetail extends GuideSummary {
  body: string;
  destination: Destination | null;
}

export interface SearchHit {
  id: string;
  title: string;
  kind: string;
  subtitle: string | null;
  lat: number | null;
  lon: number | null;
  source: PlaceSource | string;
  url: string | null;
}

export interface SearchResponse {
  query: string;
  provider: "meilisearch" | "postgres" | string;
  hits: SearchHit[];
}

export interface GeocodeResult {
  label: string;
  name: string;
  lat: number;
  lon: number;
  kind: string | null;
  source: "photon" | "nominatim" | string;
}

export interface GeocodeResponse {
  query: string;
  provider: "photon" | "nominatim" | "unavailable" | string;
  results: GeocodeResult[];
}
