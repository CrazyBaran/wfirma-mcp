import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.translation_languages import register
from wfirma_mcp.exceptions import WfirmaNotFoundError


@pytest.fixture
def mcp():
    return FastMCP("test")


@pytest.fixture
def client():
    return MagicMock()


@pytest.fixture(autouse=True)
def registered(mcp, client):
    register(mcp, client)


async def call_tool(mcp, name, **kwargs):
    result = await mcp.call_tool(name, kwargs)
    return result.content[0].text


async def test_find_translation_languages_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"translation_language": [{"id": "1", "name": "Angielski", "code": "en"}]})

    result = await call_tool(mcp, "find_translation_languages", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "translation_languages", "find",
        payload={"parameters": {"pagination": {"page": "1", "limit": "20"}}},
    )
    assert "Angielski" in result


async def test_get_translation_language_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"translation_language": {"id": "1", "name": "Angielski", "code": "en"}})

    result = await call_tool(mcp, "get_translation_language", translation_language_id=1)

    client.call.assert_called_once_with("translation_languages", "get", entity_id=1)
    assert "1" in result


async def test_translation_language_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Language not found"))

    result = await call_tool(mcp, "get_translation_language", translation_language_id=999)

    assert "Language not found" in result
