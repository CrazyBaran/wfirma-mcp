import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.payments import register
from wfirma_mcp.exceptions import WfirmaApiError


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


async def test_find_payments_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"payment": [{"id": "1", "value": "100.00"}]})

    result = await call_tool(mcp, "find_payments", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "payments",
        "find",
        payload={
            "parameters": {
                "pagination": {"page": "1", "limit": "20"},
            }
        },
    )
    assert "100.00" in result


async def test_get_payment_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"payment": {"id": "8", "value": "200.00"}})

    result = await call_tool(mcp, "get_payment", payment_id=8)

    client.call.assert_called_once_with("payments", "get", entity_id=8)
    assert "8" in result


async def test_add_payment_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"payment": {"id": "9"}})
    data = {"value": "500.00", "date": "2024-01-15"}

    result = await call_tool(mcp, "add_payment", payment=data)

    client.call.assert_called_once_with(
        "payments", "add", payload={"payment": data}
    )
    assert "9" in result


async def test_edit_payment_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"payment": {"id": "9"}})

    await call_tool(mcp, "edit_payment", payment_id=9, payment={"value": "600.00"})

    client.call.assert_called_once_with(
        "payments",
        "edit",
        entity_id=9,
        payload={"payment": {"value": "600.00"}},
    )


async def test_delete_payment_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_payment", payment_id=9)

    client.call.assert_called_once_with("payments", "delete", entity_id=9)
    assert "deleted" in result.lower()


async def test_payment_tool_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaApiError("Server error"))

    result = await call_tool(mcp, "get_payment", payment_id=999)

    assert "Server error" in result
