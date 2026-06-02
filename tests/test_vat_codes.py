import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.vat_codes import register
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


async def test_find_vat_codes_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"vat_code": [{"id": "1", "name": "23%", "value": "23"}]})

    result = await call_tool(mcp, "find_vat_codes", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "vat_codes", "find",
        payload={"parameters": {"pagination": {"page": "1", "limit": "20"}}},
    )
    assert "23%" in result


async def test_get_vat_code_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"vat_code": {"id": "2", "name": "8%", "value": "8"}})

    result = await call_tool(mcp, "get_vat_code", vat_code_id=2)

    client.call.assert_called_once_with("vat_codes", "get", entity_id=2)
    assert "2" in result


async def test_add_vat_code_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"vat_code": {"id": "9"}})
    data = {"name": "5%", "value": "5"}

    result = await call_tool(mcp, "add_vat_code", vat_code=data)

    client.call.assert_called_once_with("vat_codes", "add", payload={"vat_code": data})
    assert "9" in result


async def test_edit_vat_code_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"vat_code": {"id": "9"}})

    await call_tool(mcp, "edit_vat_code", vat_code_id=9, vat_code={"name": "5% zmieniony"})

    client.call.assert_called_once_with(
        "vat_codes", "edit", entity_id=9, payload={"vat_code": {"name": "5% zmieniony"}}
    )


async def test_delete_vat_code_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_vat_code", vat_code_id=9)

    client.call.assert_called_once_with("vat_codes", "delete", entity_id=9)
    assert "deleted" in result.lower()


async def test_vat_code_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("VAT code not found"))

    result = await call_tool(mcp, "get_vat_code", vat_code_id=999)

    assert "VAT code not found" in result
