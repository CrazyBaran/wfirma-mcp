import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.contractors import register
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


async def test_find_contractors_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"contractor": [{"id": "1", "name": "Firma ABC"}]})

    result = await call_tool(mcp, "find_contractors", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "contractors",
        "find",
        payload={
            "parameters": {
                "page": "1",
                "limit": "20",
            }
        },
    )
    assert "Firma ABC" in result


async def test_get_contractor_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"contractor": {"id": "3", "name": "Test Sp. z o.o."}})

    result = await call_tool(mcp, "get_contractor", contractor_id=3)

    client.call.assert_called_once_with("contractors", "get", entity_id=3)
    assert "3" in result


async def test_add_contractor_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"contractor": {"id": "10"}})
    data = {"name": "Nowa Firma", "nip": "1234567890"}

    result = await call_tool(mcp, "add_contractor", contractor=data)

    client.call.assert_called_once_with(
        "contractors", "add", payload={"contractor": data}
    )
    assert "10" in result


async def test_edit_contractor_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"contractor": {"id": "10"}})

    await call_tool(mcp, "edit_contractor", contractor_id=10, contractor={"name": "Zmieniona Firma"})

    client.call.assert_called_once_with(
        "contractors",
        "edit",
        entity_id=10,
        payload={"contractor": {"name": "Zmieniona Firma"}},
    )


async def test_delete_contractor_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_contractor", contractor_id=5)

    client.call.assert_called_once_with("contractors", "delete", entity_id=5)
    assert "deleted" in result.lower()


async def test_contractor_tool_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaValidationError("NIP is invalid"))

    result = await call_tool(mcp, "add_contractor", contractor={"name": "X"})

    assert "NIP is invalid" in result
