from fastapi.testclient import TestClient

from app.main import app
from app.schemas import DestinationDetail, DestinationOut

client = TestClient(app)


def test_list_destinations(monkeypatch) -> None:
    async def fake_list(session, limit: int, offset: int, query: str | None):
        return [
            DestinationOut(
                id=1,
                slug="delhi",
                name="Delhi",
                kind="city",
                state="Delhi",
                lat=28.6,
                lon=77.2,
            )
        ]

    monkeypatch.setattr("app.routers.destinations.repo.list_destinations", fake_list)

    response = client.get("/api/v1/destinations")
    assert response.status_code == 200
    body = response.json()
    assert body[0]["slug"] == "delhi"


def test_get_destination_and_404(monkeypatch) -> None:
    async def fake_get(session, slug: str):
        if slug != "delhi":
            return None
        return DestinationDetail(
            id=1, slug="delhi", name="Delhi", kind="city", state="Delhi", guides=[]
        )

    monkeypatch.setattr("app.routers.destinations.repo.get_destination", fake_get)

    response = client.get("/api/v1/destinations/delhi")
    assert response.status_code == 200
    assert response.json()["name"] == "Delhi"

    assert client.get("/api/v1/destinations/unknown").status_code == 404
