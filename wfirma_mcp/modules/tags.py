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
    async def find_tags(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
        fields: list[str] | None = None,
    ) -> str:
        """Find tags with optional filters. conditions filters records: {"name": "X"} or {"date": {"ge": "2026-01-01", "le": "2026-01-31"}} (operators: eq, ne, gt, lt, ge, le, like, not like, in, is null, is not null). fields limits the response to the listed columns in Model.field notation, e.g. ["Tag.id", "Tag.name"] - use it to keep responses small."""
        try:
            payload = find_payload(page, limit, conditions, fields)
            result = await client.call("tags", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_tag(tag_id: int) -> str:
        """Get a single tag by its ID."""
        try:
            result = await client.call("tags", "get", entity_id=tag_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_tag(tag: dict) -> str:
        """Create a new tag. tag is a dict of fields, e.g. {"name": "pilne"}."""
        try:
            result = await client.call("tags", "add", payload={"tag": tag})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_tag(tag_id: int, tag: dict) -> str:
        """Update an existing tag by ID."""
        try:
            result = await client.call("tags", "edit", entity_id=tag_id, payload={"tag": tag})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_tag(tag_id: int) -> str:
        """Delete a tag by ID."""
        try:
            await client.call("tags", "delete", entity_id=tag_id)
            return f"Tag {tag_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"
