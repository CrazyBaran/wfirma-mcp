from __future__ import annotations

import calendar
import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastmcp import FastMCP
    from wfirma_mcp.client import WfirmaClient

from wfirma_mcp.exceptions import WfirmaError
from wfirma_mcp.modules._utils import find_payload

# Module-level cache: {schema_id (str) -> full schema dict from API}
# Lifetime: server process. Cleared on restart or via clear_expense_schema_cache tool.
_schema_cache: dict[str, dict] = {}


def _get_schema_id(expense: dict) -> str | None:
    """Extract ledger_operation_schema id from an expense dict. Returns None if absent."""
    parts = expense.get("expense_parts") or {}
    part = parts.get("expense_part")
    if isinstance(part, list):
        part = part[0] if part else None
    if not part:
        return None
    sid = part.get("ledger_operation_schema", {}).get("id")
    return None if sid in (None, "0", 0) else str(sid)


def _flatten_expense(expense: dict) -> dict:
    """Flatten an expense to a reporting-friendly dict, enriched with schema fields from _schema_cache."""
    schema_id = _get_schema_id(expense)

    schema = _schema_cache.get(schema_id) if schema_id else None
    contractor_detail = expense.get("contractor_detail") or {}

    return {
        "id": expense.get("id"),
        "fullnumber": expense.get("fullnumber"),
        "date": expense.get("date"),
        "contractor_name": contractor_detail.get("name"),
        "netto": expense.get("netto"),
        "brutto": expense.get("brutto"),
        "currency": expense.get("currency"),
        "paymentstate": expense.get("paymentstate"),
        "schema_id": schema_id,
        "schema_name": schema.get("name") if schema else None,
        "schema_category": schema.get("category") if schema else None,
    }


def register(mcp: "FastMCP", client: "WfirmaClient") -> None:

    @mcp.tool()
    async def find_expenses(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
    ) -> str:
        """Find expenses with optional filters. conditions is a dict of {field: value} equality filters."""
        try:
            payload = find_payload(page, limit, conditions)
            result = await client.call("expenses", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_expense(expense_id: int) -> str:
        """Get a single expense by its ID."""
        try:
            result = await client.call("expenses", "get", entity_id=expense_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_expense(expense: dict) -> str:
        """Create a new expense. expense is a dict of fields, e.g. {"name": "Czynsz", "price": "1000.00"}."""
        try:
            result = await client.call("expenses", "add", payload={"expense": expense})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_expense(expense_id: int, expense: dict) -> str:
        """Update an existing expense by ID. expense is a dict of fields to update."""
        try:
            result = await client.call(
                "expenses", "edit", entity_id=expense_id, payload={"expense": expense}
            )
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_expense(expense_id: int) -> str:
        """Delete an expense by ID."""
        try:
            await client.call("expenses", "delete", entity_id=expense_id)
            return f"Expense {expense_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def find_expenses_by_month(year: int, month: int) -> str:
        """Fetch all expenses for a given month with resolved accounting schema names.
        Automatically paginates through all results (up to 1000 expenses).
        Returns a flat list ready for reporting, with schema_name and schema_category resolved
        from ledger_operation_schemas. Expenses without an assigned schema get null schema fields."""
        try:
            _, last_day = calendar.monthrange(year, month)
            date_from = f"{year:04d}-{month:02d}-01"
            date_to = f"{year:04d}-{month:02d}-{last_day:02d}"

            base_payload: dict = {
                "parameters": {
                    "pagination": {"page": "1", "limit": "100"},
                    "conditions": {
                        "condition": [
                            {"field": "date", "operator": "gte", "value": date_from},
                            {"field": "date", "operator": "lte", "value": date_to},
                        ]
                    },
                }
            }

            expenses_list: list[dict] = []
            total: int | None = None
            for page in range(1, 11):  # max 10 pages = 1000 expenses
                base_payload["parameters"]["pagination"] = {"page": str(page), "limit": "100"}
                result = await client.call("expenses", "find", payload=base_payload)
                raw = result.get("expense", [])
                if isinstance(raw, dict):
                    raw = [raw]
                expenses_list.extend(raw)
                if total is None:
                    total = int(result.get("parameters", {}).get("total") or 0)
                if len(expenses_list) >= total:
                    break

            # Resolve unique schema IDs not yet in cache
            for sid in {_get_schema_id(e) for e in expenses_list} - {None}:
                if sid not in _schema_cache:
                    try:
                        schema_result = await client.call(
                            "ledger_operation_schemas", "get", entity_id=int(sid)
                        )
                        schema_obj = schema_result.get("ledger_operation_schema", {})
                        if schema_obj:
                            _schema_cache[sid] = schema_obj
                    except WfirmaError:
                        pass  # graceful degradation: expense will have null schema fields

            return json.dumps(
                [_flatten_expense(e) for e in expenses_list], ensure_ascii=False
            )
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def clear_expense_schema_cache() -> str:
        """Clears the in-memory cache of ledger operation schema names.
        Call this if schemas have been renamed or reassigned in wFirma since the server started."""
        _schema_cache.clear()
        return "Schema cache cleared."
