from fastapi.testclient import TestClient

from app.main import app
from app.schemas import GeocodeResult

client = TestClient(app)


def test_geocode_uses_service(monkeypatch) -> None:
    async def fake_geocode(query: str, limit: int):
        return (
            [
                GeocodeResult(
                    label="Delhi, India",
                    name="Delhi",
                    lat=28.6,
                    lon=77.2,
                    kind="city",
                    source="photon",
                )
            ],
            "photon",
        )

    monkeypatch.setattr("app.routers.geocode.run_geocode", fake_geocode)

    response = client.get("/api/v1/geocode", params={"q": "Delhi"})
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "photon"
    assert body["results"][0]["name"] == "Delhi"


def test_geocode_requires_two_characters() -> None:
    assert client.get("/api/v1/geocode", params={"q": "D"}).status_code == 422
