import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.declaration_countries import register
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


async def test_find_declaration_countries_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"declaration_country": [{"id": "1", "name": "Polska", "code": "PL"}]})

    result = await call_tool(mcp, "find_declaration_countries", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "declaration_countries", "find",
        payload={"parameters": {"pagination": {"page": "1", "limit": "20"}}},
    )
    assert "Polska" in result


async def test_get_declaration_country_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"declaration_country": {"id": "1", "name": "Polska", "code": "PL"}})

    result = await call_tool(mcp, "get_declaration_country", declaration_country_id=1)

    client.call.assert_called_once_with("declaration_countries", "get", entity_id=1)
    assert "1" in result


async def test_declaration_country_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Country not found"))

    result = await call_tool(mcp, "get_declaration_country", declaration_country_id=999)

    assert "Country not found" in result
