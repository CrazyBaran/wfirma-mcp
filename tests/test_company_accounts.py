import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.company_accounts import register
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


async def test_find_company_accounts_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"company_account": [{"id": "1", "number": "10-00"}]})

    result = await call_tool(mcp, "find_company_accounts", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "company_accounts", "find",
        payload={"parameters": {"pagination": {"page": "1", "limit": "20"}}},
    )
    assert "10-00" in result


async def test_get_company_account_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"company_account": {"id": "1", "number": "10-00"}})

    result = await call_tool(mcp, "get_company_account", company_account_id=1)

    client.call.assert_called_once_with("company_accounts", "get", entity_id=1)
    assert "1" in result


async def test_add_company_account_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"company_account": {"id": "3"}})
    data = {"number": "20-00", "name": "Środki trwałe"}

    result = await call_tool(mcp, "add_company_account", company_account=data)

    client.call.assert_called_once_with("company_accounts", "add", payload={"company_account": data})
    assert "3" in result


async def test_edit_company_account_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"company_account": {"id": "3"}})

    await call_tool(mcp, "edit_company_account", company_account_id=3, company_account={"name": "Zmieniona nazwa"})

    client.call.assert_called_once_with(
        "company_accounts", "edit", entity_id=3,
        payload={"company_account": {"name": "Zmieniona nazwa"}}
    )


async def test_delete_company_account_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_company_account", company_account_id=3)

    client.call.assert_called_once_with("company_accounts", "delete", entity_id=3)
    assert "deleted" in result.lower()


async def test_company_account_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Account not found"))

    result = await call_tool(mcp, "get_company_account", company_account_id=999)

    assert "Account not found" in result
