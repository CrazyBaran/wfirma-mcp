import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.goods import register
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


async def test_find_goods_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"good": [{"id": "1", "name": "Usługa IT"}]})

    result = await call_tool(mcp, "find_goods", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "goods",
        "find",
        payload={
            "parameters": {
                "page": "1",
                "limit": "20",
            }
        },
    )
    assert "Usługa IT" in result


async def test_find_goods_with_conditions(mcp, client):
    client.call = AsyncMock(return_value={})

    await call_tool(mcp, "find_goods", limit=20, page=1, conditions={"name": "Usługa"})

    call_args = client.call.call_args
    payload = call_args.kwargs["payload"]
    conditions = payload["parameters"]["conditions"]
    assert conditions == {
        "condition": [{"field": "name", "operator": "eq", "value": "Usługa"}]
    }


async def test_get_good_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"good": {"id": "3", "name": "Produkt A"}})

    result = await call_tool(mcp, "get_good", good_id=3)

    client.call.assert_called_once_with("goods", "get", entity_id=3)
    assert "3" in result


async def test_add_good_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"good": {"id": "7"}})
    data = {"name": "Nowy produkt", "unit": "szt"}

    result = await call_tool(mcp, "add_good", good=data)

    client.call.assert_called_once_with(
        "goods", "add", payload={"good": data}
    )
    assert "7" in result


async def test_edit_good_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"good": {"id": "7"}})

    await call_tool(mcp, "edit_good", good_id=7, good={"unit": "kg"})

    client.call.assert_called_once_with(
        "goods",
        "edit",
        entity_id=7,
        payload={"good": {"unit": "kg"}},
    )


async def test_delete_good_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_good", good_id=7)

    client.call.assert_called_once_with("goods", "delete", entity_id=7)
    assert "deleted" in result.lower()


async def test_good_tool_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Good not found"))

    result = await call_tool(mcp, "get_good", good_id=999)

    assert "Good not found" in result
