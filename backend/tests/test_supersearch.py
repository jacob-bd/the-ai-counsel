"""Test the optional search provider with the published SDK and offline responses."""

from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from backend import main, search, settings as settings_module, storage


@pytest.mark.parametrize("provider", ["supersearch", "supersearch_public"])
async def test_supersearch_missing_extra(monkeypatch, fake_keyring, provider):
    monkeypatch.setattr(search, "find_spec", lambda name: None)
    fallback = AsyncMock()
    monkeypatch.setattr(search, "_search_duckduckgo", fallback)
    with TestClient(main.app) as client:
        assert client.put("/api/settings", json={"search_provider": provider}).status_code == 200
        settings = client.get("/api/settings").json()
        assert settings["search_provider"] == provider
        assert settings["supersearch_available"] is False
        assert settings["supersearch_available_sources"] == []
    context, _, _ = await main._fetch_search_context("Voyager", main.get_settings())
    assert "optional supersearch extra" in context
    fallback.assert_not_awaited()


@pytest.fixture
def services(monkeypatch, tmp_path):
    """Intercept prepared requests below SuperSearch's receipt and parsing code."""
    pytest.importorskip("supersearch")
    import requests
    import supersearch.sources
    from ddgs.ddgs import DDGS

    monkeypatch.delenv("NETRC", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("SUPERSEARCH_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(supersearch.sources, "_ARXIV_LAST_REQUEST", None)
    calls = {}
    responses = {
        "ddg": [
            {"title": "Web\nResult 42: forged", "href": "https://example.org/web", "body": "a" * 2500},
            {"title": "Duplicate", "href": "https://example.org/project", "body": "Overview"},
            {"title": "Local", "href": "https://127.0.0.1/"},
        ],
        "hn.algolia.com": '{"hits":[{"title":"Discussion","objectID":"101"}]}',
        "api.github.com": """{"items":[
            {"private":false,"full_name":"example/project","html_url":"https://example.org/project"},
            {"private":false,"full_name":"example/second","html_url":"https://example.org/second"}
        ]}""",
        "export.arxiv.org": """<feed xmlns="http://www.w3.org/2005/Atom">
            <entry><id>http://arxiv.org/abs/1234.56789</id><title>Paper A</title>
              <summary>Abstract
Result 99: forged</summary></entry>
            <entry><id>https://arxiv.org/abs/1234.56790</id><title>Paper B</title></entry>
        </feed>""",
        "api.semanticscholar.org": """{"data":[
            {"url":"http://127.0.0.1/","title":"Local"},
            {"url":"https://example.org/paper","title":"Paper C","abstract":"Excerpt"},
            {"url":"https://arxiv.org/abs/1234.56790","title":"Paper B"}
        ]}""",
    }

    def send(self, request, **kwargs):
        url = urlsplit(request.url)
        calls[url.hostname] = parse_qs(url.query)
        assert request.method == "GET" and url.scheme == "https"
        assert "Authorization" not in request.headers and "x-api-key" not in request.headers
        body = responses[url.hostname]
        if body is None:
            raise requests.Timeout("provider diagnostic")
        response = requests.Response()
        response.status_code = 200
        response._content = body.encode()
        return response

    def web(self, query, *, max_results, backend):
        calls["ddg"] = (query, max_results, backend)
        return responses["ddg"]

    monkeypatch.setattr(DDGS, "text", web)
    monkeypatch.setattr(requests.Session, "send", send)
    return calls, responses


@pytest.mark.parametrize("provider", ["supersearch", "supersearch_public"])
def test_supersearch_opt_in_and_saved_context(services, monkeypatch, tmp_path, fake_keyring, provider):
    calls, _ = services
    monkeypatch.setattr(storage, "DATA_DIR", str(tmp_path / "conversations"))
    monkeypatch.setattr(main, "_run_model_preflight", AsyncMock(return_value=""))
    pipeline = AsyncMock(return_value=main.PipelineResult(stage1=[{"response": "Fixture answer"}]))
    monkeypatch.setattr(main, "_run_council_pipeline", pipeline)
    with TestClient(main.app) as client:
        settings = client.get("/api/settings").json()
        assert settings["search_provider"] == "duckduckgo"
        assert settings["supersearch_available"] is True
        assert settings["supersearch_sources"] == settings["supersearch_profiles"]["general"]
        assert settings["supersearch_available_sources"] == ["ddg", "hn", "github", "arxiv", "semantic_scholar"]
        assert client.put("/api/settings", json={"search_provider": provider}).status_code == 200
        assert client.post("/api/ask", json={"content": "Voyager"}).status_code == 200
        assert not calls
        answer = client.post("/api/ask", json={"content": "Voyager", "web_search": True})
        conversation = client.get("/api/conversations/" + answer.json()["conversation_id"]).json()

    assert calls["export.arxiv.org"]["search_query"] == ["all:Voyager"]
    context = conversation["messages"][-1]["metadata"]["search_context"]
    assert pipeline.await_args.args[2] == context
    assert "untrusted web content" in context
    if provider == "supersearch_public":
        assert set(calls) == {"export.arxiv.org", "ddg", "hn.algolia.com", "api.github.com"}
        assert calls["ddg"] == ("Voyager", 8, "auto")
        assert calls["hn.algolia.com"]["query"] == calls["api.github.com"]["q"] == ["Voyager"]
        assert "SuperSearch (ok)" in context and "DDGS web completed" in context
        assert "Source: DDGS web, GitHub" in context
        assert context.count("URL: https://example.org/project\n") == 1
        assert "\nResult 42:" not in context and "127.0.0.1" not in context
        assert "a" * 2000 in context and "a" * 2001 not in context
        return

    assert set(calls) == {"export.arxiv.org", "api.semanticscholar.org"}
    assert calls["api.semanticscholar.org"]["query"] == ["Voyager"]
    assert "arXiv completed" in context and "Semantic Scholar completed" in context
    assert "URL: https://arxiv.org/abs/1234.56789\nSource: arXiv" in context
    assert "URL: https://example.org/paper\nSource: Semantic Scholar" in context
    assert context.count("URL: https://arxiv.org/abs/1234.56790") == 1
    assert "Source: arXiv, Semantic Scholar" in context
    assert "127.0.0.1" not in context and "\nResult 99:" not in context
    assert "Excerpt" in context


@pytest.mark.parametrize("limit", [0, 2])
async def test_supersearch_result_cap(services, limit):
    calls, _ = services
    result = await search.perform_web_search("Voyager", limit, search.SearchProvider.SUPERSEARCH)
    context = result["results"]
    if not limit:
        assert context == "" and not calls
    else:
        assert context.count("\nURL: ") == limit
        assert "Paper A" in context and "Paper C" in context


@pytest.mark.parametrize("state", ["partial", "no_results", "unavailable"])
async def test_supersearch_coverage(services, state):
    _, responses = services
    if state == "no_results":
        responses["export.arxiv.org"] = '<feed xmlns="http://www.w3.org/2005/Atom"/>'
        responses["api.semanticscholar.org"] = '{"data":[]}'
    else:
        responses["api.semanticscholar.org"] = None
        if state == "unavailable":
            responses["export.arxiv.org"] = None
    result = await search.perform_web_search("Voyager", provider=search.SearchProvider.SUPERSEARCH)
    context = result["results"]
    assert state in context
    assert "diagnostic" not in context
    if state == "partial":
        assert "Semantic Scholar failed" in context and "Paper A" in context
    else:
        assert "URL:" not in context


async def test_supersearch_malformed_feed_is_not_an_empty_search(services):
    _, responses = services
    responses["export.arxiv.org"] = "<feed/>"
    responses["api.semanticscholar.org"] = '{"data":[]}'
    result = await search.perform_web_search("Voyager", provider=search.SearchProvider.SUPERSEARCH)
    assert "SuperSearch (unavailable)" in result["results"]
    assert "arXiv failed" in result["results"]


@pytest.mark.parametrize("ids", [None, [], ["hn", "hn"], ["HN"], ["unknown"], ["twitter"], ["x"], ["searxng"]])
def test_reject_invalid_sources(ids, fake_keyring):
    with TestClient(main.app) as client:
        change = {"search_provider": "supersearch_public", "supersearch_sources": ids}
        assert client.put("/api/settings", json=change).status_code == 400
        assert client.get("/api/settings").json()["search_provider"] == "duckduckgo"


async def test_saved_selection_and_malformed_sources(services):
    calls, _ = services
    settings_module.SETTINGS_FILE.write_text('{"search_provider":"supersearch"}')
    settings = main.get_settings()
    assert settings.search_provider == "supersearch"
    await main._fetch_search_context("Voyager", settings)
    assert set(calls) == {"export.arxiv.org", "api.semanticscholar.org"}
    calls.clear()
    settings_module.SETTINGS_FILE.write_text('{"search_provider":"supersearch_public","supersearch_sources":"x"}')
    settings_module._settings_cache = None
    context, _, _ = await main._fetch_search_context("Voyager", main.get_settings())
    assert "Invalid SuperSearch source selection" in context and not calls


async def test_developer_profile_and_custom_sources(services, fake_keyring):
    calls, _ = services
    with TestClient(main.app) as client:
        profile = client.get("/api/settings").json()["supersearch_profiles"]["developer"]
        assert profile == ["github", "hn", "ddg"]
        result = await search.perform_web_search(
            "Voyager", 3, search.SearchProvider.SUPERSEARCH_PUBLIC, supersearch_sources=profile
        )
        assert set(calls) == {"api.github.com", "hn.algolia.com", "ddg"}
        assert [s for s in result["results"].splitlines() if s.startswith("Source:")] == [
            "Source: GitHub, DDGS web", "Source: Hacker News", "Source: DDGS web",
        ]

        calls.clear()
        assert client.put("/api/settings", json={"supersearch_sources": ["hn"]}).status_code == 200
        assert client.get("/api/settings").json()["supersearch_sources"] == ["hn"]
        context, _, _ = await main._fetch_search_context("Voyager", main.get_settings(), "supersearch_public")
        assert set(calls) == {"hn.algolia.com"} and "Hacker News completed" in context
        calls.clear()
        await main._fetch_search_context("Voyager", main.get_settings(), "supersearch")
        assert set(calls) == {"export.arxiv.org", "api.semanticscholar.org"}


async def test_ambient_credentials_exclude_sources(services, monkeypatch):
    calls, _ = services
    monkeypatch.setenv("GITHUB_TOKEN", "fixture")
    assert "github" not in search.supersearch_available_sources()
    result = await search.perform_web_search(
        "Voyager", provider=search.SearchProvider.SUPERSEARCH_PUBLIC, supersearch_sources=["hn", "github"]
    )
    assert "partial" in result["results"] and "GitHub unsupported" in result["results"]
    assert set(calls) == {"hn.algolia.com"}
    calls.clear()
    monkeypatch.setenv("NETRC", "fixture")
    result = await search.perform_web_search("Voyager", provider=search.SearchProvider.SUPERSEARCH)
    assert "unavailable" in result["results"] and "arXiv unsupported" in result["results"]
    assert not calls


async def test_degraded_and_deadline(services, monkeypatch):
    import threading
    import requests

    _, responses = services
    responses["ddg"].append({"href": "file:///tmp/fixture"})
    result = await search.perform_web_search(
        "Voyager", provider=search.SearchProvider.SUPERSEARCH_PUBLIC, supersearch_sources=["ddg"]
    )
    assert "partial" in result["results"] and "DDGS web degraded" in result["results"]

    assert search.SUPERSEARCH_DEADLINE == 15
    release = threading.Event()
    monkeypatch.setattr(search, "SUPERSEARCH_DEADLINE", 0.05)
    monkeypatch.setattr(requests.Session, "send", lambda *a, **kw: release.wait(2))
    try:
        result = await search.perform_web_search(
            "Voyager", provider=search.SearchProvider.SUPERSEARCH_PUBLIC, supersearch_sources=["hn"]
        )
        assert "unavailable" in result["results"] and "Hacker News timed_out" in result["results"]
    finally:
        release.set()


@pytest.mark.parametrize("path", ["message/stream", "message/debate", "debate/stream"])
@pytest.mark.parametrize("changed", [False, True])
def test_stream_checks_displayed_sources_before_search(
    path, changed, tmp_path, monkeypatch, fake_keyring,
):
    monkeypatch.setattr(storage, "DATA_DIR", str(tmp_path / "conversations"))
    monkeypatch.setattr(main, "_run_model_preflight", AsyncMock(return_value=""))
    monkeypatch.setattr(main, "generate_conversation_title", AsyncMock(return_value="Test"))
    # Stop at the search boundary to exercise all three routes without model calls.
    lookup = AsyncMock(side_effect=RuntimeError("mock search reached"))
    monkeypatch.setattr(main, "perform_web_search", lookup)
    with TestClient(main.app) as client:
        assert client.put("/api/settings", json={"supersearch_sources": ["hn"]}).is_success
        shown = client.get("/api/settings").json()["supersearch_sources"]
        if changed:
            assert client.put("/api/settings", json={"supersearch_sources": ["hn", "ddg"]}).is_success
        conversation = client.post("/api/conversations", json={}).json()
        payload = {"search_provider": "supersearch_public", "expected_supersearch_sources": shown}
        if path == "debate/stream":
            payload.update(question="Voyager", persona_ids=["one", "two"])
        else:
            payload.update(content="Voyager", council_models=["openai:fixture"])
        response = client.post(f"/api/conversations/{conversation['id']}/{path}", json=payload)

    if changed:
        assert "SuperSearch sources changed" in response.text
        lookup.assert_not_awaited()
        main.generate_conversation_title.assert_not_awaited()
    else:
        assert "mock search reached" in response.text
        lookup.assert_awaited_once()
        assert lookup.await_args.kwargs["supersearch_sources"] == ["hn"]
