from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import District
from app.schemas import DistrictDetail, DistrictOut


def _district_out(row: District) -> DistrictOut:
    return DistrictOut(
        id=row.id,
        slug=row.slug,
        name=row.name,
        state=row.state,
        lat=row.lat,
        lon=row.lon,
        summary=row.summary,
        facts=row.facts or {},
        landscape=row.landscape,
        landscape_confidence=row.landscape_confidence,
        best_month=row.best_month,
        best_month_confidence=row.best_month_confidence,
        crowd_level=row.crowd_level,
        crowd_confidence=row.crowd_confidence,
        budget_band=row.budget_band,
        budget_confidence=row.budget_confidence,
        model_version=row.model_version,
        wikipedia_title=row.wikipedia_title,
        wikipedia_url=row.wikipedia_url,
    )


async def _similar_rows(
    session: AsyncSession, slugs: list[str], limit: int = 5
) -> list[DistrictOut]:
    if not slugs:
        return []
    rows = (
        (await session.execute(select(District).where(District.slug.in_(slugs))))
        .scalars()
        .all()
    )
    order = {slug: index for index, slug in enumerate(slugs)}
    rows.sort(key=lambda row: order.get(row.slug, len(order)))
    return [_district_out(row) for row in rows[:limit]]


async def list_districts(
    session: AsyncSession,
    limit: int,
    offset: int,
    query: str | None,
    state: str | None,
    landscape: str | None,
) -> list[DistrictOut]:
    statement = select(District).order_by(District.name).limit(limit).offset(offset)
    if query:
        pattern = f"%{query}%"
        statement = statement.where(
            or_(District.name.ilike(pattern), District.summary.ilike(pattern))
        )
    if state:
        statement = statement.where(District.state == state)
    if landscape:
        statement = statement.where(District.landscape == landscape)
    rows = (await session.execute(statement)).scalars().all()
    return [_district_out(row) for row in rows]


async def get_district(session: AsyncSession, slug: str) -> DistrictDetail | None:
    row = (
        await session.execute(select(District).where(District.slug == slug).limit(1))
    ).scalar_one_or_none()
    if row is None:
        return None
    similar = await _similar_rows(session, list(row.similar_slugs or []))
    return DistrictDetail(
        **_district_out(row).model_dump(),
        wikipedia_title=row.wikipedia_title,
        wikipedia_url=row.wikipedia_url,
        similar=similar,
    )


async def get_similar(session: AsyncSession, slug: str, limit: int = 5) -> list[DistrictOut]:
    row = (
        await session.execute(select(District).where(District.slug == slug).limit(1))
    ).scalar_one_or_none()
    if row is None:
        return []
    return await _similar_rows(session, list(row.similar_slugs or []), limit=limit)