import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.expenses import register
from wfirma_mcp.exceptions import WfirmaNotFoundError
from wfirma_mcp.modules import expenses as expenses_module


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


async def test_find_expenses_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"expense": [{"id": "1", "name": "Czynsz"}]})

    result = await call_tool(mcp, "find_expenses", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "expenses",
        "find",
        payload={
            "parameters": {
                "pagination": {"page": "1", "limit": "20"},
            }
        },
    )
    assert "Czynsz" in result


async def test_find_expenses_with_conditions(mcp, client):
    client.call = AsyncMock(return_value={})

    await call_tool(mcp, "find_expenses", limit=20, page=1, conditions={"name": "Czynsz"})

    call_args = client.call.call_args
    payload = call_args.kwargs["payload"]
    conditions = payload["parameters"]["conditions"]
    assert conditions == {
        "condition": {"field": "name", "operator": "eq", "value": "Czynsz"}
    }


async def test_get_expense_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"expense": {"id": "5", "name": "Prąd"}})

    result = await call_tool(mcp, "get_expense", expense_id=5)

    client.call.assert_called_once_with("expenses", "get", entity_id=5)
    assert "5" in result


async def test_add_expense_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"expense": {"id": "11"}})
    data = {"name": "Nowy koszt", "price": "200.00"}

    result = await call_tool(mcp, "add_expense", expense=data)

    client.call.assert_called_once_with(
        "expenses", "add", payload={"expense": data}
    )
    assert "11" in result


async def test_edit_expense_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"expense": {"id": "11"}})

    await call_tool(mcp, "edit_expense", expense_id=11, expense={"price": "250.00"})

    client.call.assert_called_once_with(
        "expenses",
        "edit",
        entity_id=11,
        payload={"expense": {"price": "250.00"}},
    )


async def test_delete_expense_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_expense", expense_id=11)

    client.call.assert_called_once_with("expenses", "delete", entity_id=11)
    assert "deleted" in result.lower()


async def test_expense_tool_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Expense not found"))

    result = await call_tool(mcp, "get_expense", expense_id=999)

    assert "Expense not found" in result


@pytest.fixture(autouse=True)
def clear_schema_cache():
    """Ensure _schema_cache is empty before and after each test."""
    expenses_module._schema_cache.clear()
    yield
    expenses_module._schema_cache.clear()


def make_expense(eid: str, schema_id: str = "0", date: str = "2026-04-05") -> dict:
    return {
        "id": eid,
        "fullnumber": f"WH/{eid}/2026",
        "date": date,
        "netto": "100.00",
        "brutto": "123.00",
        "currency": "PLN",
        "paymentstate": "paid",
        "contractor_detail": {"name": "Acme Sp. z o.o."},
        "expense_parts": {
            "expense_part": {
                "ledger_operation_schema": {"id": schema_id}
            }
        },
    }


SCHEMA_RESPONSE = {
    "ledger_operation_schema": {
        "id": "20820628",
        "name": "Bilety pracownicy",
        "category": "expenses::cost",
        "visibility": "visible",
        "origin": "custom",
        "ledger_accountant_year": {"id": "159572"},
    }
}


async def test_find_expenses_by_month_date_range(mcp, client):
    """Correct gte/lte payload is built for the requested month."""
    client.call = AsyncMock(return_value={
        "expense": [],
        "parameters": {"total": "0", "limit": "100", "page": "1"},
    })

    await call_tool(mcp, "find_expenses_by_month", year=2026, month=4)

    first_call = client.call.call_args_list[0]
    payload = first_call.kwargs["payload"]
    conditions = payload["parameters"]["conditions"]["condition"]
    assert {"field": "date", "operator": "gte", "value": "2026-04-01"} in conditions
    assert {"field": "date", "operator": "lte", "value": "2026-04-30"} in conditions


async def test_find_expenses_by_month_february_last_day(mcp, client):
    """February 2026 uses 2026-02-28 as last day."""
    client.call = AsyncMock(return_value={
        "expense": [],
        "parameters": {"total": "0", "limit": "100", "page": "1"},
    })

    await call_tool(mcp, "find_expenses_by_month", year=2026, month=2)

    payload = client.call.call_args_list[0].kwargs["payload"]
    conditions = payload["parameters"]["conditions"]["condition"]
    assert {"field": "date", "operator": "lte", "value": "2026-02-28"} in conditions


async def test_find_expenses_by_month_flattens_with_schema(mcp, client):
    """Output includes resolved schema_name and contractor_name."""
    async def side_effect(module, action, **kwargs):
        if module == "expenses":
            return {
                "expense": [make_expense("100", schema_id="20820628")],
                "parameters": {"total": "1", "limit": "100", "page": "1"},
            }
        if module == "ledger_operation_schemas":
            return SCHEMA_RESPONSE
        return {}

    client.call = AsyncMock(side_effect=side_effect)

    result = await call_tool(mcp, "find_expenses_by_month", year=2026, month=4)
    data = json.loads(result)

    assert len(data) == 1
    assert data[0]["id"] == "100"
    assert data[0]["contractor_name"] == "Acme Sp. z o.o."
    assert data[0]["schema_id"] == "20820628"
    assert data[0]["schema_name"] == "Bilety pracownicy"
    assert data[0]["schema_category"] == "expenses::cost"
    assert data[0]["netto"] == "100.00"
    assert data[0]["brutto"] == "123.00"


async def test_find_expenses_by_month_no_schema(mcp, client):
    """Expenses with schema_id 0 get null schema fields."""
    client.call = AsyncMock(return_value={
        "expense": [make_expense("101", schema_id="0")],
        "parameters": {"total": "1", "limit": "100", "page": "1"},
    })

    result = await call_tool(mcp, "find_expenses_by_month", year=2026, month=4)
    data = json.loads(result)

    assert data[0]["schema_id"] is None
    assert data[0]["schema_name"] is None
    assert data[0]["schema_category"] is None


async def test_find_expenses_by_month_paginates(mcp, client):
    """Fetches page 2 when first page total indicates more results."""
    pages_fetched = []

    async def side_effect(module, action, **kwargs):
        if module == "expenses":
            page = int(kwargs["payload"]["parameters"]["pagination"]["page"])
            pages_fetched.append(page)
            return {
                "expense": [make_expense(str(page))],
                "parameters": {"total": "2", "limit": "100", "page": str(page)},
            }
        return {}

    client.call = AsyncMock(side_effect=side_effect)

    result = await call_tool(mcp, "find_expenses_by_month", year=2026, month=4)
    data = json.loads(result)

    assert pages_fetched == [1, 2]
    assert len(data) == 2


async def test_find_expenses_by_month_caches_schema(mcp, client):
    """Schema is fetched from API once; second call for same month reuses cache."""
    schema_fetch_count = [0]

    async def side_effect(module, action, **kwargs):
        if module == "expenses":
            return {
                "expense": [make_expense("100", schema_id="20820628")],
                "parameters": {"total": "1", "limit": "100", "page": "1"},
            }
        if module == "ledger_operation_schemas":
            schema_fetch_count[0] += 1
            return SCHEMA_RESPONSE
        return {}

    client.call = AsyncMock(side_effect=side_effect)

    await call_tool(mcp, "find_expenses_by_month", year=2026, month=4)
    await call_tool(mcp, "find_expenses_by_month", year=2026, month=4)

    assert schema_fetch_count[0] == 1


async def test_find_expenses_by_month_schema_fetch_failure_is_graceful(mcp, client):
    """If schema fetch fails, expense still appears with null schema fields."""
    async def side_effect(module, action, **kwargs):
        if module == "expenses":
            return {
                "expense": [make_expense("100", schema_id="20820628")],
                "parameters": {"total": "1", "limit": "100", "page": "1"},
            }
        raise WfirmaNotFoundError("schema not found")

    client.call = AsyncMock(side_effect=side_effect)

    result = await call_tool(mcp, "find_expenses_by_month", year=2026, month=4)
    data = json.loads(result)

    assert data[0]["id"] == "100"
    assert data[0]["schema_name"] is None


async def test_clear_expense_schema_cache(mcp, client):
    """Cache is empty after calling clear tool."""
    expenses_module._schema_cache["20820628"] = {"name": "Bilety pracownicy", "category": "expenses::cost"}

    result = await call_tool(mcp, "clear_expense_schema_cache")

    assert "cleared" in result.lower()
    assert expenses_module._schema_cache == {}
