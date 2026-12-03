from fastapi.testclient import TestClient

from app.main import app
from app.schemas import SearchHit, SearchResponse

client = TestClient(app)


def test_search_uses_service(monkeypatch) -> None:
    async def fake_search(session, query: str, limit: int) -> SearchResponse:
        return SearchResponse(
            query=query,
            provider="postgres",
            hits=[
                SearchHit(
                    id="dest:1",
                    title="Delhi",
                    kind="city",
                    source="destination",
                    url="/guides/delhi",
                )
            ],
        )

    monkeypatch.setattr("app.routers.search.run_search", fake_search)

    response = client.get("/api/v1/search", params={"q": "delhi"})
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "postgres"
    assert body["hits"][0]["title"] == "Delhi"


def test_search_requires_query() -> None:
    assert client.get("/api/v1/search").status_code == 422
