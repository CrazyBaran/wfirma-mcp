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
    async def find_translation_languages(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
    ) -> str:
        """Find translation languages (reference list for invoice translations) with optional filters."""
        try:
            payload = find_payload(page, limit, conditions)
            result = await client.call("translation_languages", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_translation_language(translation_language_id: int) -> str:
        """Get a single translation language by its ID."""
        try:
            result = await client.call("translation_languages", "get", entity_id=translation_language_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"
