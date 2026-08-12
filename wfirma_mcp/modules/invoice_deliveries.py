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
    async def find_invoice_deliveries(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
        fields: list[str] | None = None,
    ) -> str:
        """Find invoice delivery methods with optional filters. conditions filters records: {"name": "X"} or {"date": {"ge": "2026-01-01", "le": "2026-01-31"}} (operators: eq, ne, gt, lt, ge, le, like, not like, in, is null, is not null). fields limits the response to the listed columns in Model.field notation, e.g. ["InvoiceDelivery.id", "InvoiceDelivery.name"] - use it to keep responses small."""
        try:
            payload = find_payload(page, limit, conditions, fields)
            result = await client.call("invoice_deliveries", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_invoice_delivery(invoice_delivery_id: int) -> str:
        """Get a single invoice delivery method by its ID."""
        try:
            result = await client.call("invoice_deliveries", "get", entity_id=invoice_delivery_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_invoice_delivery(invoice_delivery: dict) -> str:
        """Create a new invoice delivery method. invoice_delivery is a dict of fields, e.g. {"name": "Email"}."""
        try:
            result = await client.call("invoice_deliveries", "add", payload={"invoice_delivery": invoice_delivery})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_invoice_delivery(invoice_delivery_id: int, invoice_delivery: dict) -> str:
        """Update an existing invoice delivery method by ID."""
        try:
            result = await client.call("invoice_deliveries", "edit", entity_id=invoice_delivery_id,
                                       payload={"invoice_delivery": invoice_delivery})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_invoice_delivery(invoice_delivery_id: int) -> str:
        """Delete an invoice delivery method by ID."""
        try:
            await client.call("invoice_deliveries", "delete", entity_id=invoice_delivery_id)
            return f"Invoice delivery {invoice_delivery_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"
