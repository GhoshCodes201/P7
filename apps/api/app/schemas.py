from datetime import datetime

from pydantic import BaseModel, Field


class GuideOut(BaseModel):
    id: int
    slug: str
    title: str
    published_at: datetime | None = None


class DestinationOut(BaseModel):
    id: int
    slug: str
    name: str
    kind: str
    state: str | None = None
    summary: str | None = None
    lat: float | None = None
    lon: float | None = None


class DestinationDetail(DestinationOut):
    guides: list[GuideOut] = Field(default_factory=list)


class GuideDetail(GuideOut):
    body: str
    destination: DestinationOut | None = None


class SearchHit(BaseModel):
    id: str
    title: str
    kind: str
    subtitle: str | None = None
    lat: float | None = None
    lon: float | None = None
    source: str
    url: str | None = None


class SearchResponse(BaseModel):
    query: str
    provider: str
    hits: list[SearchHit]


class GeocodeResult(BaseModel):
    label: str
    name: str
    lat: float
    lon: float
    kind: str | None = None
    source: str


class GeocodeResponse(BaseModel):
    query: str
    provider: str
    results: list[GeocodeResult]
