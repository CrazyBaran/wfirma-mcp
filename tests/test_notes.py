import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.notes import register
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


async def test_find_notes_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"note": [{"id": "1", "content": "Ważna notatka"}]})

    result = await call_tool(mcp, "find_notes", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "notes", "find",
        payload={"parameters": {"pagination": {"page": "1", "limit": "20"}}},
    )
    assert "Ważna notatka" in result


async def test_get_note_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"note": {"id": "3", "content": "Notatka"}})

    result = await call_tool(mcp, "get_note", note_id=3)

    client.call.assert_called_once_with("notes", "get", entity_id=3)
    assert "3" in result


async def test_add_note_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"note": {"id": "6"}})
    data = {"content": "Nowa notatka"}

    result = await call_tool(mcp, "add_note", note=data)

    client.call.assert_called_once_with("notes", "add", payload={"note": data})
    assert "6" in result


async def test_edit_note_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"note": {"id": "6"}})

    await call_tool(mcp, "edit_note", note_id=6, note={"content": "Zmieniona notatka"})

    client.call.assert_called_once_with(
        "notes", "edit", entity_id=6, payload={"note": {"content": "Zmieniona notatka"}}
    )


async def test_delete_note_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_note", note_id=6)

    client.call.assert_called_once_with("notes", "delete", entity_id=6)
    assert "deleted" in result.lower()


async def test_note_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Note not found"))

    result = await call_tool(mcp, "get_note", note_id=999)

    assert "Note not found" in result
