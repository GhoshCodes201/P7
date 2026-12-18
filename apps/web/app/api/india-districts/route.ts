import geoJson from "../../data/india_districts.json";

export const dynamic = "force-dynamic";

export async function GET() {
  return Response.json(geoJson, {
    headers: { "Cache-Control": "public, max-age=3600" },
  });
}