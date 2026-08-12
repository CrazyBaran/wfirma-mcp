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
    async def find_invoice_descriptions(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
        fields: list[str] | None = None,
    ) -> str:
        """Find invoice description templates with optional filters. conditions filters records: {"name": "X"} or {"date": {"ge": "2026-01-01", "le": "2026-01-31"}} (operators: eq, ne, gt, lt, ge, le, like, not like, in, is null, is not null). fields limits the response to the listed columns in Model.field notation, e.g. ["InvoiceDescription.id", "InvoiceDescription.name"] - use it to keep responses small."""
        try:
            payload = find_payload(page, limit, conditions, fields)
            result = await client.call("invoice_descriptions", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_invoice_description(invoice_description_id: int) -> str:
        """Get a single invoice description template by its ID."""
        try:
            result = await client.call("invoice_descriptions", "get", entity_id=invoice_description_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_invoice_description(invoice_description: dict) -> str:
        """Create a new invoice description template. invoice_description is a dict of fields, e.g. {"name": "Usługa IT", "content": "Świadczenie usług..."}."""
        try:
            result = await client.call("invoice_descriptions", "add",
                                       payload={"invoice_description": invoice_description})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_invoice_description(invoice_description_id: int, invoice_description: dict) -> str:
        """Update an existing invoice description template by ID."""
        try:
            result = await client.call("invoice_descriptions", "edit", entity_id=invoice_description_id,
                                       payload={"invoice_description": invoice_description})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_invoice_description(invoice_description_id: int) -> str:
        """Delete an invoice description template by ID."""
        try:
            await client.call("invoice_descriptions", "delete", entity_id=invoice_description_id)
            return f"Invoice description {invoice_description_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"
