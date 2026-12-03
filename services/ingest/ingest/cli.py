import argparse
import asyncio
import json
from pathlib import Path

from ingest import coverage, meili, osm, wikivoyage
from ingest.config import settings
from ingest.db import SessionLocal
from ingest.runs import track_run


async def cmd_osm(args: argparse.Namespace) -> None:
    if args.geojson:
        geojson = Path(args.geojson)
    elif args.pbf:
        geojson = osm.extract_pois(Path(args.pbf), Path(args.workdir))
    else:
        raise SystemExit("osm requires --pbf or --geojson")

    pois = list(osm.iter_geojson(geojson))
    if args.limit:
        pois = pois[: args.limit]

    async with SessionLocal() as session:
        async with track_run(session, "osm") as stats:
            stats["source_file"] = str(geojson)
            stats["extracted"] = len(pois)
            stats["upserted"] = await osm.load_pois(session, pois)

    print(json.dumps(stats, indent=2))


async def cmd_wikivoyage(args: argparse.Namespace) -> None:
    async with SessionLocal() as session:
        async with track_run(session, "wikivoyage") as stats:
            stats["query"] = args.query
            stats["lang"] = args.lang
            stats["upserted"] = await wikivoyage.ingest_wikivoyage(
                session, args.query, args.limit, args.lang
            )

    print(json.dumps(stats, indent=2))


async def cmd_index(_: argparse.Namespace) -> None:
    async with SessionLocal() as session:
        async with track_run(session, "meilisearch") as stats:
            stats["index"] = settings.meili_index
            stats["documents"] = await meili.index_places(session, settings)

    print(json.dumps(stats, indent=2))


async def cmd_coverage(_: argparse.Namespace) -> None:
    async with SessionLocal() as session:
        print(json.dumps(await coverage.collect_coverage(session), indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ingest", description="P7 data ingest pipelines")
    sub = parser.add_subparsers(dest="command", required=True)

    osm_parser = sub.add_parser("osm", help="Extract and load OSM POIs")
    osm_parser.add_argument("--pbf", help="Path to an OSM PBF extract")
    osm_parser.add_argument("--geojson", help="Path to an already exported GeoJSON file")
    osm_parser.add_argument("--workdir", default="/data/osm", help="Working directory")
    osm_parser.add_argument("--limit", type=int, help="Load at most N POIs")
    osm_parser.set_defaults(func=cmd_osm)

    wiki_parser = sub.add_parser("wikivoyage", help="Fetch Wikivoyage pages")
    wiki_parser.add_argument("--query", required=True, help="Search query")
    wiki_parser.add_argument("--limit", type=int, default=50, help="Number of pages")
    wiki_parser.add_argument("--lang", default="en", help="Wiki language code")
    wiki_parser.set_defaults(func=cmd_wikivoyage)

    index_parser = sub.add_parser("index", help="Index places in Meilisearch")
    index_parser.set_defaults(func=cmd_index)

    coverage_parser = sub.add_parser("coverage", help="Report data coverage")
    coverage_parser.set_defaults(func=cmd_coverage)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    asyncio.run(args.func(args))


if __name__ == "__main__":
    main()
