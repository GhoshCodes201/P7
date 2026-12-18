from geoalchemy2 import Geometry
from sqlalchemy import cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Destination, Guide
from app.schemas import DestinationDetail, DestinationOut, GuideDetail, GuideOut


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


def _destination_out(destination: Destination | None) -> DestinationOut | None:
    if destination is None:
        return None
    return DestinationOut(
        id=destination.id,
        slug=destination.slug,
        name=destination.name,
        kind=destination.kind,
        state=destination.state,
        summary=destination.summary,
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


async def list_guides(
    session: AsyncSession,
    limit: int,
    offset: int,
    query: str | None = None,
) -> list[GuideDetail]:
    statement = (
        select(Guide, Destination)
        .outerjoin(Destination, Guide.destination_id == Destination.id)
        .where(Guide.published_at.is_not(None))
    )
    if query:
        pattern = f"%{query}%"
        statement = statement.where(
            or_(
                Guide.title.ilike(pattern),
                Guide.body.ilike(pattern),
                Destination.name.ilike(pattern),
            )
        )
    statement = statement.order_by(Guide.published_at.desc()).limit(limit).offset(offset)

    rows = (await session.execute(statement)).all()
    return [
        GuideDetail(
            id=guide.id,
            slug=guide.slug,
            title=guide.title,
            body=guide.body,
            published_at=guide.published_at,
            destination=_destination_out(destination),
        )
        for guide, destination in rows
    ]


async def get_guide(session: AsyncSession, slug: str) -> GuideDetail | None:
    statement = (
        select(Guide, Destination)
        .outerjoin(Destination, Guide.destination_id == Destination.id)
        .where(Guide.slug == slug)
        .limit(1)
    )
    row = (await session.execute(statement)).first()
    if row is None:
        return None
    guide, destination = row
    return GuideDetail(
        id=guide.id,
        slug=guide.slug,
        title=guide.title,
        body=guide.body,
        published_at=guide.published_at,
        destination=_destination_out(destination),
    )
