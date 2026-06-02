import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.ledger_operation_schemas import register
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


async def test_get_ledger_operation_schema_calls_client(mcp, client):
    client.call = AsyncMock(return_value={
        "ledger_operation_schema": {
            "id": "20820628",
            "name": "Bilety pracownicy",
            "category": "expenses::cost",
            "visibility": "visible",
            "origin": "custom",
            "ledger_accountant_year": {"id": "159572"},
        }
    })

    result = await call_tool(mcp, "get_ledger_operation_schema", schema_id=20820628)

    client.call.assert_called_once_with(
        "ledger_operation_schemas", "get", entity_id=20820628
    )
    assert "Bilety pracownicy" in result
    data = json.loads(result)
    assert data["ledger_operation_schema"]["id"] == "20820628"


async def test_get_ledger_operation_schema_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Not found"))

    result = await call_tool(mcp, "get_ledger_operation_schema", schema_id=999)

    assert "Not found" in result
