from geoalchemy2 import Geometry
from sqlalchemy import cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Destination, Guide
from app.schemas import DestinationDetail, DestinationOut, GuideOut


def _lon_lat():
    geometry = cast(Destination.location, Geometry)
    return func.ST_X(geometry).label("lon"), func.ST_Y(geometry).label("lat")


def _to_out(row) -> DestinationOut:
    return DestinationOut(
        id=row.id,
        slug=row.slug,
        name=row.name,
        kind=row.kind,
        state=row.state,
        summary=row.summary,
        lat=row.lat,
        lon=row.lon,
    )


async def list_destinations(
    session: AsyncSession, limit: int, offset: int, query: str | None = None
) -> list[DestinationOut]:
    lon, lat = _lon_lat()
    statement = select(
        Destination.id,
        Destination.slug,
        Destination.name,
        Destination.kind,
        Destination.state,
        Destination.summary,
        lon,
        lat,
    )
    if query:
        statement = statement.where(Destination.name.ilike(f"%{query}%"))
    statement = statement.order_by(Destination.name).limit(limit).offset(offset)

    rows = (await session.execute(statement)).all()
    return [_to_out(row) for row in rows]


async def get_destination(session: AsyncSession, slug: str) -> DestinationDetail | None:
    lon, lat = _lon_lat()
    statement = (
        select(
            Destination.id,
            Destination.slug,
            Destination.name,
            Destination.kind,
            Destination.state,
            Destination.summary,
            lon,
            lat,
        )
        .where(Destination.slug == slug)
        .limit(1)
    )
    row = (await session.execute(statement)).first()
    if row is None:
        return None

    guides = (
        await session.execute(
            select(Guide)
            .where(Guide.destination_id == row.id)
            .order_by(Guide.published_at.desc().nullslast())
        )
    ).scalars()

    return DestinationDetail(
        **_to_out(row).model_dump(),
        guides=[
            GuideOut(
                id=guide.id,
                slug=guide.slug,
                title=guide.title,
                published_at=guide.published_at,
            )
            for guide in guides
        ],
    )
