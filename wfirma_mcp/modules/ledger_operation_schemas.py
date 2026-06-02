from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastmcp import FastMCP
    from wfirma_mcp.client import WfirmaClient

from wfirma_mcp.exceptions import WfirmaError


def register(mcp: "FastMCP", client: "WfirmaClient") -> None:

    @mcp.tool()
    async def get_ledger_operation_schema(schema_id: int) -> str:
        """Get a ledger operation schema (accounting category) by its ID.
        Returns the full schema object: id, name, category, visibility, origin, ledger_accountant_year."""
        try:
            result = await client.call(
                "ledger_operation_schemas", "get", entity_id=schema_id
            )
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"
