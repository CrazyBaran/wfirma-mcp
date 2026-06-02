import pytest
from unittest.mock import AsyncMock, MagicMock

from fastmcp import FastMCP
from wfirma_mcp.modules.tags import register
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


async def test_find_tags_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"tag": [{"id": "1", "name": "pilne"}]})

    result = await call_tool(mcp, "find_tags", limit=20, page=1, conditions={})

    client.call.assert_called_once_with(
        "tags", "find",
        payload={"parameters": {"pagination": {"page": "1", "limit": "20"}}},
    )
    assert "pilne" in result


async def test_get_tag_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"tag": {"id": "2", "name": "vip"}})

    result = await call_tool(mcp, "get_tag", tag_id=2)

    client.call.assert_called_once_with("tags", "get", entity_id=2)
    assert "2" in result


async def test_add_tag_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"tag": {"id": "5"}})
    data = {"name": "nowy-tag"}

    result = await call_tool(mcp, "add_tag", tag=data)

    client.call.assert_called_once_with("tags", "add", payload={"tag": data})
    assert "5" in result


async def test_edit_tag_calls_client(mcp, client):
    client.call = AsyncMock(return_value={"tag": {"id": "5"}})

    await call_tool(mcp, "edit_tag", tag_id=5, tag={"name": "zmieniony"})

    client.call.assert_called_once_with(
        "tags", "edit", entity_id=5, payload={"tag": {"name": "zmieniony"}}
    )


async def test_delete_tag_calls_client(mcp, client):
    client.call = AsyncMock(return_value={})

    result = await call_tool(mcp, "delete_tag", tag_id=5)

    client.call.assert_called_once_with("tags", "delete", entity_id=5)
    assert "deleted" in result.lower()


async def test_tag_returns_error_on_exception(mcp, client):
    client.call = AsyncMock(side_effect=WfirmaNotFoundError("Tag not found"))

    result = await call_tool(mcp, "get_tag", tag_id=999)

    assert "Tag not found" in result
