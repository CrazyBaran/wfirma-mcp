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
    async def find_vat_codes(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
        fields: list[str] | None = None,
    ) -> str:
        """Find VAT codes with optional filters. conditions filters records: {"name": "X"} or {"date": {"ge": "2026-01-01", "le": "2026-01-31"}} (operators: eq, ne, gt, lt, ge, le, like, not like, in, is null, is not null). fields limits the response to the listed columns in Model.field notation, e.g. ["VatCode.id", "VatCode.name"] - use it to keep responses small."""
        try:
            payload = find_payload(page, limit, conditions, fields)
            result = await client.call("vat_codes", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_vat_code(vat_code_id: int) -> str:
        """Get a single VAT code by its ID."""
        try:
            result = await client.call("vat_codes", "get", entity_id=vat_code_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_vat_code(vat_code: dict) -> str:
        """Create a new VAT code. vat_code is a dict of fields, e.g. {"name": "23%", "value": "23"}."""
        try:
            result = await client.call("vat_codes", "add", payload={"vat_code": vat_code})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_vat_code(vat_code_id: int, vat_code: dict) -> str:
        """Update an existing VAT code by ID."""
        try:
            result = await client.call("vat_codes", "edit", entity_id=vat_code_id, payload={"vat_code": vat_code})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_vat_code(vat_code_id: int) -> str:
        """Delete a VAT code by ID."""
        try:
            await client.call("vat_codes", "delete", entity_id=vat_code_id)
            return f"VAT code {vat_code_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"
