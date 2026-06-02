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
    async def find_declaration_countries(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
    ) -> str:
        """Find declaration countries (reference list) with optional filters. conditions is a dict of {field: value} equality filters."""
        try:
            payload = find_payload(page, limit, conditions)
            result = await client.call("declaration_countries", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_declaration_country(declaration_country_id: int) -> str:
        """Get a single declaration country by its ID."""
        try:
            result = await client.call("declaration_countries", "get", entity_id=declaration_country_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"
