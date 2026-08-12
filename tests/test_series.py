import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.series import register
from wfirma_mcp.exceptions import WfirmaValidationError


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


async def test_find_series_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"series": [{"id": "1", "name": "FV"}]})

    result = await call_tool(mcp, "find_series", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "series",
        "find",
        payload={
            "parameters": {
                "page": "1",
                "limit": "20",
            }
        },
    )
    assert "FV" in result


async def test_find_series_with_conditions(mcp, client):
    client.call = AsyncMock(return_value={})

    await call_tool(mcp, "find_series", limit=20, page=1, conditions={"name": "FV"})

    call_args = client.call.call_args
    payload = call_args.kwargs["payload"]
    conditions = payload["parameters"]["conditions"]
    assert conditions == {
        "condition": [{"field": "name", "operator": "eq", "value": "FV"}]
    }


async def test_get_series_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"series": {"id": "2", "name": "PRO"}})

    result = await call_tool(mcp, "get_series", series_id=2)

    client.call.assert_called_once_with("series", "get", entity_id=2)
    assert "2" in result


async def test_add_series_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"series": {"id": "4"}})
    data = {"name": "KOREKTA", "pattern": "KOR/%year%/%number%"}

    result = await call_tool(mcp, "add_series", series=data)

    client.call.assert_called_once_with(
        "series", "add", payload={"series": data}
    )
    assert "4" in result


async def test_edit_series_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"series": {"id": "4"}})

    await call_tool(mcp, "edit_series", series_id=4, series={"name": "KOREKTA2"})

    client.call.assert_called_once_with(
        "series",
        "edit",
        entity_id=4,
        payload={"series": {"name": "KOREKTA2"}},
    )


async def test_delete_series_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_series", series_id=4)

    client.call.assert_called_once_with("series", "delete", entity_id=4)
    assert "deleted" in result.lower()


async def test_series_tool_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaValidationError("Series name taken"))

    result = await call_tool(mcp, "add_series", series={"name": "FV"})

    assert "Series name taken" in result
