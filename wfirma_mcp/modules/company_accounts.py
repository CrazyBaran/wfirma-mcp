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
    async def find_company_accounts(
        limit: int = 20,
        page: int = 1,
        conditions: dict = {},
    ) -> str:
        """Find company accounts (chart of accounts) with optional filters. conditions is a dict of {field: value} equality filters."""
        try:
            payload = find_payload(page, limit, conditions)
            result = await client.call("company_accounts", "find", payload=payload)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def get_company_account(company_account_id: int) -> str:
        """Get a single company account by its ID."""
        try:
            result = await client.call("company_accounts", "get", entity_id=company_account_id)
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def add_company_account(company_account: dict) -> str:
        """Create a new company account. company_account is a dict of fields, e.g. {"number": "10-00", "name": "Kasa"}."""
        try:
            result = await client.call("company_accounts", "add", payload={"company_account": company_account})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def edit_company_account(company_account_id: int, company_account: dict) -> str:
        """Update an existing company account by ID."""
        try:
            result = await client.call("company_accounts", "edit", entity_id=company_account_id,
                                       payload={"company_account": company_account})
            return json.dumps(result, ensure_ascii=False)
        except WfirmaError as e:
            return f"Error: {e}"

    @mcp.tool()
    async def delete_company_account(company_account_id: int) -> str:
        """Delete a company account by ID."""
        try:
            await client.call("company_accounts", "delete", entity_id=company_account_id)
            return f"Company account {company_account_id} deleted successfully."
        except WfirmaError as e:
            return f"Error: {e}"
