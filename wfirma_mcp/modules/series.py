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
    async def find_series(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
        fields: list[str] | None = None,
    ) -> str:
        """Find invoice series/numbering schemes with optional filters. conditions filters records: {"name": "X"} or {"date": {"ge": "2026-01-01", "le": "2026-01-31"}} (operators: eq, ne, gt, lt, ge, le, like, not like, in, is null, is not null). fields limits the response to the listed columns in Model.field notation, e.g. ["Series.id", "Series.name"] - use it to keep responses small."""
        try:
            payload = find_payload(page, limit, conditions, fields)
            result = await client.call("series", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_series(series_id: int) -> str:
        """Get a single invoice series by its ID."""
        try:
            result = await client.call("series", "get", entity_id=series_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_series(series: dict) -> str:
        """Create a new invoice series. series is a dict of fields, e.g. {"name": "FV", "pattern": "FV/%year%/%number%"}."""
        try:
            result = await client.call("series", "add", payload={"series": series})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_series(series_id: int, series: dict) -> str:
        """Update an existing invoice series by ID. series is a dict of fields to update."""
        try:
            result = await client.call("series", "edit", entity_id=series_id, payload={"series": series})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_series(series_id: int) -> str:
        """Delete an invoice series by ID."""
        try:
            await client.call("series", "delete", entity_id=series_id)
            return f"Series {series_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"
