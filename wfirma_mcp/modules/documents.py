from __future__ import annotations

import base64
import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastmcp import FastMCP
    from wfirma_mcp.client import WfirmaClient

from wfirma_mcp.exceptions import WfirmaError
from wfirma_mcp.modules._utils import find_payload


def register(mcp: "FastMCP", client: "WfirmaClient") -> None:

    @mcp.tool()
    async def find_documents(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
        fields: list[str] | None = None,
    ) -> str:
        """Find documents (attachments) with optional filters. Documents attach to many object types via the object_name/object_id pair - object_name is one of invoice, expense, good, warehouse_document, declaration_header, fixed_asset and others. conditions filters records: {"object_id": "494019476"} for one invoice's attachments, {"object_name": "invoice"} for all invoice attachments, or {"date": {"ge": "2026-01-01", "le": "2026-01-31"}} (operators: eq, ne, gt, lt, ge, le, like, not like, in, is null, is not null). fields limits the response to the listed columns in Model.field notation, e.g. ["Document.id", "Document.name", "Document.object_id"] - documents carry 48 columns, so use it to keep responses small."""
        try:
            payload = find_payload(page, limit, conditions, fields)
            result = await client.call("documents", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_document(document_id: int) -> str:
        """Get a single document's metadata by its ID. Use download_document to fetch the file itself."""
        try:
            result = await client.call("documents", "get", entity_id=document_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def download_document(document_id: int) -> str:
        """Download an attached document (e.g. a PDF) by its ID. Returns JSON with the file base64-encoded in content_base64, plus its size in bytes. Use find_documents to get document IDs for a given invoice or expense."""
        try:
            content = await client.call_raw("documents", "download", entity_id=document_id)
            encoded = base64.b64encode(content).decode("ascii")
            return json.dumps({
                "document_id": document_id,
                "size_bytes": len(content),
                "content_base64": encoded,
            })
        except WfirmaError as e:
            return f"Error: {e}"
