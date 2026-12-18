import type {
  Destination,
  GuideDetail,
  SearchResponse,
} from "@p7/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function readJson<T>(response: Response): Promise<T> {
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return (await response.json()) as T;
}

export function getDestinations(limit = 100, query = ""): Promise<Destination[]> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (query) params.set("q", query);
  return fetch(`${API_URL}/api/v1/destinations?${params.toString()}`).then((response) =>
      readJson<Destination[]>(response),
    );
}

export function getGuides(limit = 50, query = ""): Promise<GuideDetail[]> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (query) params.set("q", query);
  return fetch(`${API_URL}/api/v1/guides?${params.toString()}`).then((response) =>
    readJson<GuideDetail[]>(response),
  );
}

export function getGuide(slug: string): Promise<GuideDetail> {
  return fetch(`${API_URL}/api/v1/guides/${encodeURIComponent(slug)}`).then((response) =>
    readJson<GuideDetail>(response),
  );
}

export function searchPlaces(query: string, limit = 20): Promise<SearchResponse> {
  const params = new URLSearchParams({ q: query, limit: String(limit) });
  return fetch(`${API_URL}/api/v1/search?${params.toString()}`).then((response) =>
    readJson<SearchResponse>(response),
  );
}