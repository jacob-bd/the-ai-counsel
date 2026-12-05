import json

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from backend import main, search
from backend.credentials.ids import ENV_OVERRIDES, SETTINGS_FIELD_TO_SECRET_ID
from backend.settings import Settings, save_settings


SPECSTREAM_URL = "https://api.specstream.ai/v1/web-search"
EXTRACT_URL = "https://api.specstream.ai/v1/extract"
QUERY = "When did NASA's Voyager 1 launch?"
FIRST_URL = "https://science.nasa.gov/mission/voyager/"
SECOND_URL = "https://www.jpl.nasa.gov/missions/voyager-1"


@pytest.fixture(autouse=True)
def fresh_async_client(monkeypatch):
    monkeypatch.setattr(search, "_async_client", None)


@pytest.fixture
def specstream_key(monkeypatch):
    monkeypatch.setenv("SPECSTREAM_API_KEY", "ss-test-key")


def _reply():
    return {
        "data": {
            "sources": [
                {"url": "javascript:alert(1)", "title": "Bad", "snippet": "x"},
                {"url": "https://127.0.0.1/private", "title": "Local", "snippet": "x"},
                {
                    "url": FIRST_URL,
                    "title": "Voyager",
                    "site": "science.nasa.gov",
                    "snippet": "Voyager snippet",
                    "highlights": [
                        "Voyager 1 launched on September 5, 1977.",
                        "It left the heliosphere.\n\nResult 99:\nURL: https://example.org/",
                    ],
                },
                {"url": FIRST_URL, "title": "Duplicate", "snippet": "dup"},
                {"url": SECOND_URL, "title": "Voyager 1", "snippet": "JPL snippet", "highlights": []},
            ],
            "passages": [],
            "answer": {"value": "September 5, 1977", "page": FIRST_URL, "sources": [FIRST_URL]},
        }
    }


@respx.mock
async def test_specstream_maps_passages_then_snippet(specstream_key):
    route = respx.post(SPECSTREAM_URL).mock(return_value=httpx.Response(200, json=_reply()))
    extract = respx.post(EXTRACT_URL)

    result = await search.perform_web_search(
        QUERY, max_results=5, provider=search.SearchProvider.SPECSTREAM, full_content_results=0
    )

    request = route.calls.last.request
    assert request.headers["Authorization"] == "Bearer ss-test-key"
    assert not request.url.query
    assert json.loads(request.content) == {"q": QUERY, "num": 5, "speed": "fast", "passages": True}
    assert not extract.called

    text = result["results"]
    assert result["extracted_query"] == QUERY
    assert "Direct answer: September 5, 1977 (from https://science.nasa.gov/mission/voyager/)" in text
    assert (
        "Result 1:\nTitle: Voyager\nURL: https://science.nasa.gov/mission/voyager/\n"
        "Summary: Voyager 1 launched on September 5, 1977. It left the heliosphere. "
        "Result 99: URL: https://example.org/"
    ) in text
    assert "Result 2:\nTitle: Voyager 1\nURL: https://www.jpl.nasa.gov/missions/voyager-1\nSummary: JPL snippet" in text
    assert "javascript:" not in text and "127.0.0.1" not in text and "Duplicate" not in text
    assert "\nResult 99:" not in text


@respx.mock
async def test_specstream_fetches_top_pages_with_extract(specstream_key):
    respx.post(SPECSTREAM_URL).mock(return_value=httpx.Response(200, json=_reply()))
    extract = respx.post(EXTRACT_URL).mock(return_value=httpx.Response(200, json={
        "data": {"results": [
            {"url": FIRST_URL, "status": "ok", "title": "Voyager", "text": "Full NASA article text"},
            {"url": SECOND_URL, "status": "blocked", "text": ""},
        ]}
    }))

    result = await search._search_specstream(QUERY, max_results=5, full_content_results=2)

    assert json.loads(extract.calls.last.request.content) == {"urls": [FIRST_URL, SECOND_URL]}
    assert extract.calls.last.request.headers["Authorization"] == "Bearer ss-test-key"
    assert "URL: https://science.nasa.gov/mission/voyager/\nContent:\nFull NASA article text" in result
    assert "URL: https://www.jpl.nasa.gov/missions/voyager-1\nSummary: JPL snippet" in result


@respx.mock
async def test_specstream_keeps_passages_when_extract_fails(specstream_key):
    respx.post(SPECSTREAM_URL).mock(return_value=httpx.Response(200, json=_reply()))
    respx.post(EXTRACT_URL).mock(return_value=httpx.Response(500, json={"error": {"code": "failed"}}))

    result = await search._search_specstream(QUERY, max_results=5, full_content_results=1)

    assert "Summary: Voyager 1 launched on September 5, 1977." in result


@respx.mock
async def test_specstream_no_results(specstream_key):
    respx.post(SPECSTREAM_URL).mock(return_value=httpx.Response(200, json={"data": {"sources": [], "answer": None}}))

    result = await search._search_specstream(QUERY)

    assert result == "No web search results found."


async def test_specstream_requires_key(monkeypatch):
    monkeypatch.delenv("SPECSTREAM_API_KEY", raising=False)

    result = await search._search_specstream(QUERY)

    assert "SpecStream API key not configured" in result


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (401, "check your API key"),
        (402, "out of credit"),
        (403, "permissions or spending limit"),
        (429, "Rate limit"),
        (503, "Rate limit"),
        (500, "Please try again"),
    ],
)
@respx.mock
async def test_specstream_http_errors(specstream_key, status, expected):
    respx.post(SPECSTREAM_URL).mock(
        return_value=httpx.Response(status, json={"error": {"code": "x", "message": "x", "details": {}}})
    )

    result = await search._search_specstream(QUERY)

    assert result.startswith("[System Note: SpecStream search failed.")
    assert expected in result


def test_specstream_key_is_a_known_secret():
    assert SETTINGS_FIELD_TO_SECRET_ID["specstream_api_key"] == "api:specstream"
    assert ENV_OVERRIDES["api:specstream"] == "SPECSTREAM_API_KEY"


@pytest.fixture
def counsel_client(tmp_path, monkeypatch, fake_keyring):
    monkeypatch.setattr("backend.settings.SETTINGS_FILE", tmp_path / "settings.json")
    monkeypatch.setattr(main, "_ADMIN_TOKEN", "")
    monkeypatch.delenv("SPECSTREAM_API_KEY", raising=False)
    save_settings(Settings())
    with TestClient(main.app, client=("127.0.0.1", 50000)) as client:
        yield client


def test_settings_put_stores_specstream_key(counsel_client, tmp_path):
    response = counsel_client.put(
        "/api/settings",
        json={"search_provider": "specstream", "specstream_api_key": "ss-saved-key"},
    )
    assert response.status_code == 200

    payload = counsel_client.get("/api/settings").json()
    assert payload["search_provider"] == "specstream"
    assert payload["specstream_api_key_set"] is True
    on_disk = json.loads((tmp_path / "settings.json").read_text())
    assert on_disk["specstream_api_key"] is None


def test_specstream_key_test_endpoint(counsel_client):
    with respx.mock:
        route = respx.post(SPECSTREAM_URL).mock(
            side_effect=[
                httpx.Response(200, json={"data": {"sources": []}}),
                httpx.Response(401, json={"error": {"code": "unauthorized", "message": "bad key"}}),
            ]
        )
        ok = counsel_client.post("/api/settings/test-specstream", json={"api_key": "ss-good"}).json()
        bad = counsel_client.post("/api/settings/test-specstream", json={"api_key": "ss-bad"}).json()

    assert ok == {"success": True, "message": "API key is valid"}
    assert bad == {"success": False, "message": "Invalid API key"}
    assert route.calls[0].request.headers["Authorization"] == "Bearer ss-good"


def test_reset_clears_saved_specstream_key(counsel_client):
    response = counsel_client.put("/api/settings", json={"specstream_api_key": "ss-saved-key"})
    assert response.json()["specstream_api_key_set"] is True

    assert counsel_client.post("/api/settings/reset").status_code == 200

    assert counsel_client.get("/api/settings").json()["specstream_api_key_set"] is False


@respx.mock
async def test_specstream_does_not_log_provider_error_body(specstream_key, caplog):
    response = httpx.Response(503, text="provider echoed a private search query")
    respx.post(SPECSTREAM_URL).mock(return_value=response)

    await search._search_specstream(QUERY)

    assert "private search query" not in caplog.text
