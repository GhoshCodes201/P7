from fastapi.testclient import TestClient

from app.main import app
from app.routers import districts as districts_router
from app.schemas import DistrictDetail, DistrictOut

client = TestClient(app)


def district(slug: str = "krishna", **overrides) -> DistrictOut:
    values = {
        "id": 1,
        "slug": slug,
        "name": "Krishna",
        "state": "Andhra Pradesh",
        "lat": 16.0,
        "lon": 80.0,
        "summary": "Coastal Andhra district.",
        "facts": {"population": 1800000},
        "landscape": "coastal",
        "landscape_confidence": 0.7,
        "best_month": "monsoon",
        "best_month_confidence": 0.5,
        "crowd_level": "moderate",
        "crowd_confidence": 0.4,
        "budget_band": "moderate",
        "budget_confidence": 0.3,
        "model_version": "test",
        "wikipedia_title": "Krishna district",
        "wikipedia_url": "https://en.wikipedia.org/wiki/Krishna_district",
    }
    values.update(overrides)
    return DistrictOut(**values)


def test_list_districts(monkeypatch) -> None:
    async def fake_list(session, limit, offset, q, state, landscape):
        return [district()]

    monkeypatch.setattr(districts_router.repo, "list_districts", fake_list)

    response = client.get("/api/v1/districts?limit=5")
    assert response.status_code == 200
    body = response.json()
    assert body[0]["slug"] == "krishna"
    assert body[0]["landscape"] == "coastal"


def test_get_district_and_404(monkeypatch) -> None:
    async def fake_get(session, slug):
        if slug != "krishna":
            return None
        return DistrictDetail(
            **district().model_dump(),
            similar=[district("guntur")],
        )

    monkeypatch.setattr(districts_router.repo, "get_district", fake_get)

    response = client.get("/api/v1/districts/krishna")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Krishna"
    assert body["similar"][0]["slug"] == "guntur"

    assert client.get("/api/v1/districts/unknown").status_code == 404


def test_get_similar(monkeypatch) -> None:
    async def fake_similar(session, slug, limit=5):
        return [district("guntur"), district("nellore")]

    monkeypatch.setattr(districts_router.repo, "get_similar", fake_similar)

    response = client.get("/api/v1/districts/krishna/similar?limit=5")
    assert response.status_code == 200
    assert [item["slug"] for item in response.json()] == ["guntur", "nellore"]