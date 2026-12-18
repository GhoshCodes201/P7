from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import DestinationOut, GuideDetail

client = TestClient(app)


def _guide() -> GuideDetail:
    return GuideDetail(
        id=1,
        slug="delhi-first-timers",
        title="Delhi for first-timers",
        body="Start early at Humayun's Tomb.",
        published_at=datetime(2026, 1, 1, tzinfo=UTC),
        destination=DestinationOut(
            id=1,
            slug="delhi",
            name="Delhi",
            kind="city",
            state="Delhi",
        ),
    )


def test_list_guides(monkeypatch) -> None:
    async def fake_list(session, limit: int, offset: int, query: str | None):
        assert (limit, offset, query) == (10, 0, "delhi")
        return [_guide()]

    monkeypatch.setattr("app.routers.guides.repo.list_guides", fake_list)

    response = client.get("/api/v1/guides", params={"limit": 10, "q": "delhi"})

    assert response.status_code == 200
    body = response.json()
    assert body[0]["slug"] == "delhi-first-timers"
    assert body[0]["body"].startswith("Start early")
    assert body[0]["destination"]["slug"] == "delhi"


def test_get_guide_and_404(monkeypatch) -> None:
    async def fake_get(session, slug: str):
        return _guide() if slug == "delhi-first-timers" else None

    monkeypatch.setattr("app.routers.guides.repo.get_guide", fake_get)

    response = client.get("/api/v1/guides/delhi-first-timers")
    assert response.status_code == 200
    assert response.json()["title"] == "Delhi for first-timers"

    assert client.get("/api/v1/guides/unknown").status_code == 404