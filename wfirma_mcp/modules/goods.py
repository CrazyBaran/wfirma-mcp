from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastmcp import FastMCP
    from wfirma_mcp.client import WfirmaClient

from wfirma_mcp.exceptions import WfirmaError
from wfirma_mcp.modules._utils import find_payload


def register(mcp: "FastMCP", client: "WfirmaClient") -> None:

    @mcp.tool()
    async def find_goods(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
        fields: list[str] | None = None,
    ) -> str:
        """Find goods/products with optional filters. conditions filters records: {"name": "X"} or {"date": {"ge": "2026-01-01", "le": "2026-01-31"}} (operators: eq, ne, gt, lt, ge, le, like, not like, in, is null, is not null). fields limits the response to the listed columns in Model.field notation, e.g. ["Good.id", "Good.name"] - use it to keep responses small."""
        try:
            payload = find_payload(page, limit, conditions, fields)
            result = await client.call("goods", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_good(good_id: int) -> str:
        """Get a single good/product by its ID."""
        try:
            result = await client.call("goods", "get", entity_id=good_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_good(good: dict) -> str:
        """Create a new good/product. good is a dict of fields, e.g. {"name": "Usługa IT", "unit": "szt", "price": "100.00"}."""
        try:
            result = await client.call("goods", "add", payload={"good": good})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_good(good_id: int, good: dict) -> str:
        """Update an existing good/product by ID. good is a dict of fields to update."""
        try:
            result = await client.call("goods", "edit", entity_id=good_id, payload={"good": good})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_good(good_id: int) -> str:
        """Delete a good/product by ID."""
        try:
            await client.call("goods", "delete", entity_id=good_id)
            return f"Good {good_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"
