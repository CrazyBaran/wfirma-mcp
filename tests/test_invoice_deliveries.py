import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.invoice_deliveries import register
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


async def test_find_invoice_deliveries_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice_delivery": [{"id": "1", "name": "Email"}]})

    result = await call_tool(mcp, "find_invoice_deliveries", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "invoice_deliveries", "find",
        payload={"parameters": {"pagination": {"page": "1", "limit": "20"}}},
    )
    assert "Email" in result


async def test_get_invoice_delivery_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice_delivery": {"id": "1", "name": "Email"}})

    result = await call_tool(mcp, "get_invoice_delivery", invoice_delivery_id=1)

    client.call.assert_called_once_with("invoice_deliveries", "get", entity_id=1)
    assert "1" in result


async def test_add_invoice_delivery_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice_delivery": {"id": "4"}})
    data = {"name": "Pocztą"}

    result = await call_tool(mcp, "add_invoice_delivery", invoice_delivery=data)

    client.call.assert_called_once_with("invoice_deliveries", "add", payload={"invoice_delivery": data})
    assert "4" in result


async def test_edit_invoice_delivery_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice_delivery": {"id": "4"}})

    await call_tool(mcp, "edit_invoice_delivery", invoice_delivery_id=4, invoice_delivery={"name": "Kurier"})

    client.call.assert_called_once_with(
        "invoice_deliveries", "edit", entity_id=4,
        payload={"invoice_delivery": {"name": "Kurier"}}
    )


async def test_delete_invoice_delivery_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_invoice_delivery", invoice_delivery_id=4)

    client.call.assert_called_once_with("invoice_deliveries", "delete", entity_id=4)
    assert "deleted" in result.lower()


async def test_invoice_delivery_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Delivery not found"))

    result = await call_tool(mcp, "get_invoice_delivery", invoice_delivery_id=999)

    assert "Delivery not found" in result
