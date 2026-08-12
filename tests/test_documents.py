import base64
import json

import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.documents import register
from wfirma_mcp.exceptions import WfirmaNotFoundError


@pytest.fixture
def mcp():
    return FastMCP("test")


@pytest.fixture
def client():
    return MagicMock()


@pytest.fixture(autouse=True)
def registered(mcp, client):
    register(mcp, client)


async def call_tool(mcp, name, **kwargs):
    result = await mcp.call_tool(name, kwargs)
    return result.content[0].text


async def test_find_documents_calls_client(mcp, client):
    client.call = AsyncMock(
        return_value={"document": [{"id": "1", "name": "faktura.pdf"}]}
    )

    result = await call_tool(mcp, "find_documents", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "documents", "find",
        payload={"parameters": {"page": "1", "limit": "20"}},
    )
    assert "faktura.pdf" in result


async def test_find_documents_passes_conditions_and_fields(mcp, client):
    client.call = AsyncMock(return_value={"document": {"id": "1"}})

    await call_tool(
        mcp, "find_documents",
        limit=5, page=2,
        conditions={"object_name": "invoice"},
        fields=["Document.id", "Document.name"],
    )

    client.call.assert_called_once_with(
        "documents", "find",
        payload={
            "parameters": {
                "fields": {"field": ["Document.id", "Document.name"]},
                "conditions": {
                    "condition": [
                        {"field": "object_name", "operator": "eq", "value": "invoice"}
                    ]
                },
                "page": "2",
                "limit": "5",
            }
        },
    )


async def test_get_document_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"document": {"id": "42"}})

    result = await call_tool(mcp, "get_document", document_id=42)

    client.call.assert_called_once_with("documents", "get", entity_id=42)
    assert "42" in result


async def test_download_document_returns_base64(mcp, client):
    client.call_raw = AsyncMock(return_value=b"%PDF-1.4 binary")

    result = await call_tool(mcp, "download_document", document_id=7)

    client.call_raw.assert_called_once_with("documents", "download", entity_id=7)
    payload = json.loads(result)
    assert payload["document_id"] == 7
    assert payload["size_bytes"] == len(b"%PDF-1.4 binary")
    assert base64.b64decode(payload["content_base64"]) == b"%PDF-1.4 binary"


async def test_download_document_reports_error(mcp, client):
    client.call_raw = AsyncMock(side_effect=WfirmaNotFoundError("Not found"))

    result = await call_tool(mcp, "download_document", document_id=999)

    assert result.startswith("Error:")
    assert "Not found" in result


async def test_find_documents_reports_error(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Not found"))

    result = await call_tool(mcp, "find_documents")

    assert result.startswith("Error:")
