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
    async def find_notes(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
        fields: list[str] | None = None,
    ) -> str:
        """Find notes with optional filters. conditions filters records: {"name": "X"} or {"date": {"ge": "2026-01-01", "le": "2026-01-31"}} (operators: eq, ne, gt, lt, ge, le, like, not like, in, is null, is not null). fields limits the response to the listed columns in Model.field notation, e.g. ["Note.id", "Note.name"] - use it to keep responses small."""
        try:
            payload = find_payload(page, limit, conditions, fields)
            result = await client.call("notes", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_note(note_id: int) -> str:
        """Get a single note by its ID."""
        try:
            result = await client.call("notes", "get", entity_id=note_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_note(note: dict) -> str:
        """Create a new note. note is a dict of fields, e.g. {"content": "Ważna notatka"}."""
        try:
            result = await client.call("notes", "add", payload={"note": note})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_note(note_id: int, note: dict) -> str:
        """Update an existing note by ID."""
        try:
            result = await client.call("notes", "edit", entity_id=note_id, payload={"note": note})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_note(note_id: int) -> str:
        """Delete a note by ID."""
        try:
            await client.call("notes", "delete", entity_id=note_id)
            return f"Note {note_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"
