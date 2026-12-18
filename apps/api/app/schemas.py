from datetime import datetime
from typing import Any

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


class DistrictOut(BaseModel):
    id: int
    slug: str
    name: str
    state: str | None = None
    lat: float | None = None
    lon: float | None = None
    summary: str | None = None
    facts: dict[str, Any] = Field(default_factory=dict)
    landscape: str | None = None
    landscape_confidence: float | None = None
    best_month: str | None = None
    best_month_confidence: float | None = None
    crowd_level: str | None = None
    crowd_confidence: float | None = None
    budget_band: str | None = None
    budget_confidence: float | None = None
    model_version: str | None = None
    wikipedia_title: str | None = None
    wikipedia_url: str | None = None


class DistrictDetail(DistrictOut):
    wikipedia_title: str | None = None
    wikipedia_url: str | None = None
    similar: list[DistrictOut] = Field(default_factory=list)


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
