"""Tests for council management MCP tools."""

import json
import pytest
import respx
import httpx
from the_ai_counsel_mcp.server import create_server


@pytest.fixture
def server():
    return create_server(base_url="http://test:8001")


from the_ai_counsel_mcp.tests.conftest import get_text, get_json


@pytest.mark.asyncio
async def test_list_models_returns_model_info(server):
    with respx.mock:
        respx.get("http://test:8001/api/models").mock(
            return_value=httpx.Response(200, json={"models": [
                {
                    "id": "openrouter:openai/gpt-4.1",
                    "name": "GPT-4.1",
                    "provider": "OpenRouter",
                    "is_free": False,
                }
            ]})
        )
        respx.get("http://test:8001/api/models/direct").mock(
            return_value=httpx.Response(200, json={"models": []})
        )
        respx.get("http://test:8001/api/ollama/tags").mock(
            return_value=httpx.Response(200, json={"models": []})
        )
        respx.get("http://test:8001/api/custom-endpoint/models").mock(
            return_value=httpx.Response(200, json={"models": []})
        )
        result = await server.call_tool("providers", {"action": "list_models"})
        text = get_text(result)
        assert "GPT-4.1" in text
        assert "OpenRouter" in text
        assert "Found 1 models" in text


@pytest.mark.asyncio
async def test_list_models_free_flag(server):
    with respx.mock:
        respx.get("http://test:8001/api/models").mock(
            return_value=httpx.Response(200, json={"models": [
                {
                    "id": "openrouter:meta-llama/llama-3-8b-instruct:free",
                    "name": "Llama 3 8B",
                    "provider": "OpenRouter",
                    "is_free": True,
                }
            ]})
        )
        respx.get("http://test:8001/api/models/direct").mock(
            return_value=httpx.Response(200, json={"models": []})
        )
        respx.get("http://test:8001/api/ollama/tags").mock(
            return_value=httpx.Response(200, json={"models": []})
        )
        respx.get("http://test:8001/api/custom-endpoint/models").mock(
            return_value=httpx.Response(200, json={"models": []})
        )
        result = await server.call_tool("providers", {"action": "list_models"})
        text = get_text(result)
        assert "(free)" in text


@pytest.mark.asyncio
async def test_list_models_empty(server):
    with respx.mock:
        for url in [
            "http://test:8001/api/models",
            "http://test:8001/api/models/direct",
            "http://test:8001/api/ollama/tags",
            "http://test:8001/api/custom-endpoint/models",
        ]:
            respx.get(url).mock(return_value=httpx.Response(200, json={"models": []}))
        result = await server.call_tool("providers", {"action": "list_models"})
        text = get_text(result)
        assert "No models available" in text


@pytest.mark.asyncio
async def test_get_council_config(server):
    with respx.mock:
        respx.get("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={
                "council_models": ["openai:gpt-4.1"],
                "chairman_model": "anthropic:claude-sonnet-4",
                "council_temperature": 0.5,
                "chairman_temperature": 0.4,
                "stage2_temperature": 0.3,
                "execution_mode": "full",
                "search_provider": "duckduckgo",
                "search_keyword_extraction": "direct",
                "search_result_count": 8,
                "search_hybrid_mode": True,
                "full_content_results": 3,
                "font_size": "default",
                "title_prompt": "Title prompt",
                "query_prompt": "Query prompt",
            })
        )
        result = await server.call_tool("council_settings", {"action": "get"})
        text = get_text(result)
        assert "council_models" in text
        assert "chairman_model" in text
        assert "openai:gpt-4.1" in text
        assert "anthropic:claude-sonnet-4" in text
        assert "duckduckgo" in text
        data = get_json(result)
        assert data["supersearch_available"] is False  # Older backend without the flag
        assert data["search_result_count"] == 8
        assert data["search_hybrid_mode"] is True
        assert data["full_content_results"] == 3
        assert data["font_size"] == "default"
        assert data["title_prompt"] == "Title prompt"
        assert data["query_prompt"] == "Query prompt"
        assert "council_presets" in data


@pytest.mark.asyncio
@pytest.mark.parametrize("available", [True, False])
async def test_supersearch_availability_is_read_only(server, available):
    tool = next(t for t in await server.list_tools() if t.name == "council_settings")
    assert "supersearch_available" not in tool.inputSchema["properties"]
    assert "supersearch_available_sources" not in tool.inputSchema["properties"]
    with respx.mock:
        respx.get("http://test:8001/api/settings").respond(200, json={
            "search_provider": "supersearch",
            "supersearch_available": available,
            "supersearch_available_sources": ["hn"] if available else [],
            "supersearch_sources": ["hn"],
            "supersearch_profiles": {"developer": ["github", "hn", "ddg"]},
            "supersearch_source_names": {"hn": "Hacker News"},
        })
        result = await server.call_tool("council_settings", {"action": "get"})
        config = get_json(result)
        assert config["search_provider"] == "supersearch"
        assert config["supersearch_available"] is available
        assert config["supersearch_available_sources"] == (["hn"] if available else [])
        assert config["supersearch_sources"] == ["hn"]
        assert config["supersearch_profiles"]["developer"] == ["github", "hn", "ddg"]
        assert config["supersearch_source_names"]["hn"] == "Hacker News"


@pytest.mark.asyncio
async def test_public_search_settings(server):
    with respx.mock:
        update = respx.put("http://test:8001/api/settings").respond(200, json={"success": True})
        settings = {"search_provider": "supersearch_public", "supersearch_sources": ["hn", "github"]}
        result = await server.call_tool("council_settings", {"action": "update", **settings})
        assert get_json(result)["status"] == "updated"
        assert json.loads(update.calls.last.request.content) == settings
        result = await server.call_tool("providers", {
            "action": "set_search", "provider": "supersearch_public", "api_key": "test-key",
        })
        assert get_text(result).startswith("Error")
        assert update.call_count == 1


@pytest.mark.asyncio
async def test_configure_council_too_few_models(server):
    result = await server.call_tool("council_settings", {"action": "update", "models": []})
    text = get_text(result)
    assert "Error" in text
    assert "1-8" in text


@pytest.mark.asyncio
async def test_configure_council_too_many_models(server):
    models = [f"openai:model-{i}" for i in range(9)]
    result = await server.call_tool("council_settings", {"action": "update", "models": models})
    text = get_text(result)
    assert "Error" in text
    assert "1-8" in text


@pytest.mark.asyncio
async def test_configure_council_invalid_mode(server):
    result = await server.call_tool("council_settings", {"action": "update", "execution_mode": "invalid"})
    text = get_text(result)
    assert "Error" in text


@pytest.mark.asyncio
async def test_configure_council_no_args(server):
    result = await server.call_tool("council_settings", {"action": "update"})
    text = get_text(result)
    assert "no update fields" in text


@pytest.mark.asyncio
async def test_configure_council_success(server):
    with respx.mock:
        respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("council_settings", {"action": "update", 
            "models": ["openai:gpt-4.1", "anthropic:claude-sonnet-4"],
            "chairman": "anthropic:claude-opus-4",
            "execution_mode": "full",
            "font_size": "large",
        })
        data = get_json(result)
        assert data["status"] == "updated"
        assert "council_models" in data["fields"]
        assert "execution_mode" in data["fields"]
        assert "font_size" in data["fields"]


@pytest.mark.asyncio
async def test_configure_council_temperatures_only(server):
    with respx.mock:
        respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("council_settings", {"action": "update", 
            "council_temperature": 0.7,
            "chairman_temperature": 0.3,
        })
        data = get_json(result)
        assert data["status"] == "updated"


@pytest.mark.asyncio
async def test_set_search_provider_invalid(server):
    result = await server.call_tool("providers", {"action": "set_search", "provider": "notreal"})
    text = get_text(result)
    assert "Error" in text
    assert "notreal" in text


@pytest.mark.asyncio
async def test_set_search_provider_duckduckgo(server):
    with respx.mock:
        respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("providers", {"action": "set_search", "provider": "duckduckgo"})
        text = get_text(result)
        assert "duckduckgo" in text
        assert "Error" not in text


@pytest.mark.asyncio
async def test_set_search_provider_tinyfish_with_key(server):
    with respx.mock:
        respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("providers", {"action": "set_search", 
            "provider": "tinyfish",
            "api_key": "tf-key-abc123",
        })
        text = get_text(result)
        assert "tinyfish" in text
        assert "API key saved" in text


@pytest.mark.asyncio
async def test_set_search_provider_keenable_rejects_api_key(server):
    result = await server.call_tool("providers", {"action": "set_search",
        "provider": "keenable",
        "api_key": "kn-key",
    })
    text = get_text(result)
    assert text.startswith("Error")
    assert "KEENABLE_API_KEY" in text


@pytest.mark.asyncio
@pytest.mark.parametrize("provider", ["WebRouter", "SuperSearch"])
async def test_set_search_provider_rejects_api_key(server, provider):
    result = await server.call_tool("providers", {
        "action": "set_search", "provider": provider.lower(), "api_key": "test-key",
    })
    assert get_text(result) == f"Error: {provider} uses keyless access here. Omit api_key."


@pytest.mark.asyncio
async def test_set_search_provider_specstream_with_key(server):
    with respx.mock:
        update = respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("providers", {"action": "set_search",
            "provider": "specstream",
            "api_key": "ss-key-abc123",
        })
        text = get_text(result)
        assert "specstream" in text
        assert json.loads(update.calls.last.request.content) == {
            "search_provider": "specstream",
            "specstream_api_key": "ss-key-abc123",
        }


@pytest.mark.asyncio
async def test_set_search_provider_searchapi_with_key(server):
    with respx.mock:
        update = respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("providers", {"action": "set_search",
            "provider": "searchapi",
            "api_key": "sa-key-abc123",
        })
        text = get_text(result)
        assert "searchapi" in text
        assert json.loads(update.calls.last.request.content) == {
            "search_provider": "searchapi",
            "searchapi_api_key": "sa-key-abc123",
        }


@pytest.mark.asyncio
async def test_set_search_provider_valid_options(server):
    """All valid provider names should succeed (mocked backend)."""
    valid_providers = ("duckduckgo", "tavily", "brave", "serper", "tinyfish", "parallel", "keenable", "specstream", "searchapi", "webrouter", "supersearch", "supersearch_public")
    for provider in valid_providers:
        with respx.mock:
            respx.put("http://test:8001/api/settings").mock(
                return_value=httpx.Response(200, json={"success": True})
            )
            result = await server.call_tool("providers", {"action": "set_search", "provider": provider})
            text = get_text(result)
            assert "Error" not in text, f"Provider '{provider}' should be valid but got: {text}"


# ── Extended configure_council tests ────────────────────────────────────────

@pytest.mark.asyncio
@pytest.mark.parametrize("provider", ["parallel", "webrouter", "supersearch", "supersearch_public"])
async def test_configure_council_with_keyless_search(server, provider):
    with respx.mock:
        update = respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("council_settings", {
            "action": "update", "search_provider": provider,
        })
        assert get_json(result)["status"] == "updated"
        assert json.loads(update.calls.last.request.content) == {"search_provider": provider}


@pytest.mark.asyncio
async def test_configure_council_with_stage1_prompt(server):
    with respx.mock:
        respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("council_settings", {"action": "update", 
            "stage1_prompt": "You are a helpful expert council member.",
        })
        data = get_json(result)
        assert data["status"] == "updated"


@pytest.mark.asyncio
async def test_configure_council_with_search_and_prompt_fields(server):
    with respx.mock:
        request = respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("council_settings", {"action": "update",
            "title_prompt": "Make a short title for {user_query}",
            "query_prompt": "Search for {user_query}",
            "search_provider": "tinyfish",
            "search_keyword_extraction": "llm",
            "search_result_count": 12,
            "search_hybrid_mode": False,
            "full_content_results": 7,
        })
        data = get_json(result)
        assert data["status"] == "updated"
        assert "title_prompt" in data["fields"]
        assert "search_result_count" in data["fields"]

        payload = request.calls.last.request.content
        import json
        sent = json.loads(payload)
        assert sent["query_prompt"] == "Search for {user_query}"
        assert sent["search_provider"] == "tinyfish"
        assert sent["search_keyword_extraction"] == "llm"
        assert sent["search_result_count"] == 12
        assert sent["search_hybrid_mode"] is False
        assert sent["full_content_results"] == 7


@pytest.mark.asyncio
async def test_configure_council_rejects_invalid_search_tuning(server):
    result = await server.call_tool("council_settings", {"action": "update", "search_result_count": 4})
    assert "search_result_count" in get_text(result)

    result = await server.call_tool("council_settings", {"action": "update", "full_content_results": 11})
    assert "full_content_results" in get_text(result)


@pytest.mark.asyncio
async def test_configure_council_with_enabled_providers(server):
    with respx.mock:
        respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("council_settings", {"action": "update", 
            "enabled_providers": {"openrouter": True, "ollama": False},
        })
        data = get_json(result)
        assert data["status"] == "updated"


@pytest.mark.asyncio
async def test_configure_council_with_response_language(server):
    with respx.mock:
        respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("council_settings", {
            "action": "update",
            "response_language": "Spanish",
            "date_format": "DD/MM/YYYY",
        })
        data = get_json(result)
        assert data["status"] == "updated"
        payload = json.loads(respx.calls.last.request.content)
        assert payload["response_language"] == "Spanish"
        assert payload["date_format"] == "DD/MM/YYYY"


# ── set_api_key tests ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_set_api_key_valid_provider(server):
    with respx.mock:
        respx.put("http://test:8001/api/settings").mock(
            return_value=httpx.Response(200, json={"success": True})
        )
        result = await server.call_tool("providers", {"action": "set_api_key", 
            "provider": "openai",
            "api_key": "sk-test-key",
        })
        text = get_text(result)
        assert "openai" in text
        assert "saved" in text


@pytest.mark.asyncio
async def test_set_api_key_invalid_provider(server):
    result = await server.call_tool("providers", {"action": "set_api_key", "provider": "notreal", "api_key": "x"})
    text = get_text(result)
    assert "Error" in text
    assert "notreal" in text


# ── export_config tests ──────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_export_config(server):
    with respx.mock:
        respx.get("http://test:8001/api/settings/export").mock(
            return_value=httpx.Response(200, json={
                "council_models": ["openai:gpt-4.1"],
                "openai_api_key": "sk-real-key",
            })
        )
        result = await server.call_tool("config_backup", {"action": "export"})
        text = get_text(result)
        assert "council_models" in text
        assert "openai_api_key" in text


# ── import_config tests ──────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_import_config_valid(server):
    import json
    with respx.mock:
        respx.post("http://test:8001/api/settings/import").mock(
            return_value=httpx.Response(200, json={"status": "imported"})
        )
        config = json.dumps({"council_models": ["openai:gpt-4.1", "anthropic:claude-sonnet-4"]})
        result = await server.call_tool("config_backup", {"action": "import", "config_json": config})
        text = get_text(result)
        assert "imported" in text.lower()


@pytest.mark.asyncio
async def test_import_config_invalid_json(server):
    result = await server.call_tool("config_backup", {"action": "import", "config_json": "not-json{"})
    text = get_text(result)
    assert "Error" in text


# ── reset_config tests ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_reset_config(server):
    with respx.mock:
        respx.post("http://test:8001/api/settings/reset").mock(
            return_value=httpx.Response(200, json={"status": "reset"})
        )
        result = await server.call_tool("config_backup", {"action": "reset"})
        text = get_text(result)
        assert "reset" in text.lower()
