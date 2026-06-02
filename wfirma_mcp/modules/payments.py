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
    async def find_payments(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
    ) -> str:
        """Find payments with optional filters. conditions is a dict of {field: value} equality filters."""
        try:
            payload = find_payload(page, limit, conditions)
            result = await client.call("payments", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_payment(payment_id: int) -> str:
        """Get a single payment by its ID."""
        try:
            result = await client.call("payments", "get", entity_id=payment_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_payment(payment: dict) -> str:
        """Create a new payment. payment is a dict of fields, e.g. {"value": "100.00", "date": "2024-01-15"}."""
        try:
            result = await client.call("payments", "add", payload={"payment": payment})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_payment(payment_id: int, payment: dict) -> str:
        """Update an existing payment by ID. payment is a dict of fields to update."""
        try:
            result = await client.call("payments", "edit", entity_id=payment_id, payload={"payment": payment})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_payment(payment_id: int) -> str:
        """Delete a payment by ID."""
        try:
            await client.call("payments", "delete", entity_id=payment_id)
            return f"Payment {payment_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"
