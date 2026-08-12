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
    async def find_contractors(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
        fields: list[str] | None = None,
    ) -> str:
        """Find contractors with optional filters. conditions filters records: {"name": "X"} or {"date": {"ge": "2026-01-01", "le": "2026-01-31"}} (operators: eq, ne, gt, lt, ge, le, like, not like, in, is null, is not null). fields limits the response to the listed columns in Model.field notation, e.g. ["Contractor.id", "Contractor.name"] - use it to keep responses small."""
        try:
            payload = find_payload(page, limit, conditions, fields)
            result = await client.call("contractors", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_contractor(contractor_id: int) -> str:
        """Get a single contractor by its ID."""
        try:
            result = await client.call("contractors", "get", entity_id=contractor_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_contractor(contractor: dict) -> str:
        """Create a new contractor. contractor is a dict of fields, e.g. {"name": "Firma XYZ", "nip": "1234567890"}."""
        try:
            result = await client.call("contractors", "add", payload={"contractor": contractor})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_contractor(contractor_id: int, contractor: dict) -> str:
        """Update an existing contractor by ID. contractor is a dict of fields to update."""
        try:
            result = await client.call("contractors", "edit", entity_id=contractor_id, payload={"contractor": contractor})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_contractor(contractor_id: int) -> str:
        """Delete a contractor by ID."""
        try:
            await client.call("contractors", "delete", entity_id=contractor_id)
            return f"Contractor {contractor_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"
