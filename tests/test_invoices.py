import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.invoices import register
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


async def test_find_invoices_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice": [{"id": "1"}]})

    result = await call_tool(mcp, "find_invoices", limit=10, page=2, conditions={})

    client.call.assert_called_once_with(
        "invoices",
        "find",
        payload={
            "parameters": {
                "page": "2",
                "limit": "10",
            }
        },
    )
    assert "id" in result


async def test_find_invoices_with_conditions(mcp, client):
    client.call = AsyncMock(return_value={})

    await call_tool(mcp, "find_invoices", limit=20, page=1, conditions={"payment_state": "unpaid"})

    call_args = client.call.call_args
    payload = call_args.kwargs["payload"]
    conditions = payload["parameters"]["conditions"]
    assert conditions == {
        "condition": [{"field": "payment_state", "operator": "eq", "value": "unpaid"}]
    }


async def test_get_invoice_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice": {"id": "42", "number": "FV/1/2024"}})

    result = await call_tool(mcp, "get_invoice", invoice_id=42)

    client.call.assert_called_once_with("invoices", "get", entity_id=42)
    assert "42" in result


async def test_add_invoice_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice": {"id": "5"}})
    invoice_data = {"payment_method": "transfer", "currency": "PLN"}

    result = await call_tool(mcp, "add_invoice", invoice=invoice_data)

    client.call.assert_called_once_with(
        "invoices", "add", payload={"invoice": invoice_data}
    )
    assert "5" in result


async def test_edit_invoice_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice": {"id": "5"}})

    await call_tool(mcp, "edit_invoice", invoice_id=5, invoice={"currency": "EUR"})

    client.call.assert_called_once_with(
        "invoices", "edit", entity_id=5, payload={"invoice": {"currency": "EUR"}}
    )


async def test_delete_invoice_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_invoice", invoice_id=7)

    client.call.assert_called_once_with("invoices", "delete", entity_id=7)
    assert "deleted" in result.lower()


async def test_tool_returns_error_string_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Invoice not found"))

    result = await call_tool(mcp, "get_invoice", invoice_id=999)

    assert "Invoice not found" in result


async def test_download_invoice_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice": {"content": "base64data"}})

    result = await call_tool(mcp, "download_invoice", invoice_id=1, format="pdf")

    client.call.assert_called_once_with(
        "invoices",
        "download",
        entity_id=1,
        payload={"download_invoice": {"type": "pdf"}},
    )


async def test_send_invoice_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "send_invoice", invoice_id=1, email="test@example.com")

    client.call.assert_called_once_with(
        "invoices",
        "send",
        entity_id=1,
        payload={"send_invoice": {"email": "test@example.com"}},
    )
