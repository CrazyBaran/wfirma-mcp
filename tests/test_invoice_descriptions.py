import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.invoice_descriptions import register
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


async def test_find_invoice_descriptions_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice_description": [{"id": "1", "name": "Standardowa"}]})

    result = await call_tool(mcp, "find_invoice_descriptions", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "invoice_descriptions", "find",
        payload={"parameters": {"pagination": {"page": "1", "limit": "20"}}},
    )
    assert "Standardowa" in result


async def test_get_invoice_description_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice_description": {"id": "1", "name": "Standardowa"}})

    result = await call_tool(mcp, "get_invoice_description", invoice_description_id=1)

    client.call.assert_called_once_with("invoice_descriptions", "get", entity_id=1)
    assert "1" in result


async def test_add_invoice_description_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice_description": {"id": "3"}})
    data = {"name": "Opis usługi", "content": "Świadczenie usług IT"}

    result = await call_tool(mcp, "add_invoice_description", invoice_description=data)

    client.call.assert_called_once_with("invoice_descriptions", "add", payload={"invoice_description": data})
    assert "3" in result


async def test_edit_invoice_description_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"invoice_description": {"id": "3"}})

    await call_tool(mcp, "edit_invoice_description", invoice_description_id=3,
                    invoice_description={"content": "Nowy opis"})

    client.call.assert_called_once_with(
        "invoice_descriptions", "edit", entity_id=3,
        payload={"invoice_description": {"content": "Nowy opis"}}
    )


async def test_delete_invoice_description_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_invoice_description", invoice_description_id=3)

    client.call.assert_called_once_with("invoice_descriptions", "delete", entity_id=3)
    assert "deleted" in result.lower()


async def test_invoice_description_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Description not found"))

    result = await call_tool(mcp, "get_invoice_description", invoice_description_id=999)

    assert "Description not found" in result
