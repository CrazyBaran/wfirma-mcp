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
    async def find_invoices(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
        fields: list[str] | None = None,
    ) -> str:
        """Find invoices with optional filters. conditions filters records: {"name": "X"} or {"date": {"ge": "2026-01-01", "le": "2026-01-31"}} (operators: eq, ne, gt, lt, ge, le, like, not like, in, is null, is not null). fields limits the response to the listed columns in Model.field notation, e.g. ["Invoice.id", "Invoice.name"] - use it to keep responses small."""
        try:
            payload = find_payload(page, limit, conditions, fields)
            result = await client.call("invoices", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_invoice(invoice_id: int) -> str:
        """Get a single invoice by its ID."""
        try:
            result = await client.call("invoices", "get", entity_id=invoice_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_invoice(invoice: dict) -> str:
        """Create a new invoice. invoice is a dict of invoice fields, e.g. {"payment_method": "transfer", "currency": "PLN"}."""
        try:
            result = await client.call("invoices", "add", payload={"invoice": invoice})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_invoice(invoice_id: int, invoice: dict) -> str:
        """Update an existing invoice by ID. invoice is a dict of fields to update."""
        try:
            result = await client.call("invoices", "edit", entity_id=invoice_id, payload={"invoice": invoice})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_invoice(invoice_id: int) -> str:
        """Delete an invoice by ID."""
        try:
            await client.call("invoices", "delete", entity_id=invoice_id)
            return f"Invoice {invoice_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def download_invoice(invoice_id: int, format: str = "pdf") -> str:
        """Download an invoice as PDF or PNG. Returns base64-encoded file content. format: 'pdf' or 'png'."""
        try:
            result = await client.call(
                "invoices",
                "download",
                entity_id=invoice_id,
                payload={"download_invoice": {"type": format}},
            )
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def send_invoice(invoice_id: int, email: str) -> str:
        """Send an invoice by email."""
        try:
            await client.call(
                "invoices",
                "send",
                entity_id=invoice_id,
                payload={"send_invoice": {"email": email}},
            )
            return f"Invoice {invoice_id} sent to {email}."
        except WfirmaError as e:
            return f"Error: {e}"
