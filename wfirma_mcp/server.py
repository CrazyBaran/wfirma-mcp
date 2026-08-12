from __future__ import annotations

import os

from fastmcp import FastMCP

from wfirma_mcp.client import WfirmaClient
from wfirma_mcp.config import load_config
from wfirma_mcp.modules import (
    invoices, contractors, payments,
    expenses, goods, series,
    tags, vat_codes, notes, company_accounts,
    declaration_countries, invoice_deliveries,
    invoice_descriptions, translation_languages,
    documents, ledger_operation_schemas,
)


def create_server() -> FastMCP:
    config = load_config()
    client = WfirmaClient(config)

    mcp = FastMCP(
        "wFirma MCP",
        instructions=(
            "This server provides access to the wFirma.pl accounting system. "
            "Use the tools to manage invoices, contractors, payments, expenses, goods, series, "
            "tags, VAT codes, notes, company accounts, invoice deliveries, invoice descriptions, "
            "declaration countries, translation languages, documents (file attachments), "
            "and ledger operation schemas. "
            "All monetary values are strings in the format '100.00'. "
            "Dates use the format 'YYYY-MM-DD'."
        ),
    )

    invoices.register(mcp, client)
    contractors.register(mcp, client)
    payments.register(mcp, client)
    expenses.register(mcp, client)
    goods.register(mcp, client)
    series.register(mcp, client)
    tags.register(mcp, client)
    vat_codes.register(mcp, client)
    notes.register(mcp, client)
    company_accounts.register(mcp, client)
    declaration_countries.register(mcp, client)
    invoice_deliveries.register(mcp, client)
    invoice_descriptions.register(mcp, client)
    translation_languages.register(mcp, client)
    documents.register(mcp, client)
    ledger_operation_schemas.register(mcp, client)

    return mcp


def main() -> None:
    mcp = create_server()
    transport = os.getenv("WFIRMA_TRANSPORT", "stdio")

    if transport == "http":
        port = int(os.getenv("WFIRMA_HTTP_PORT", "8000"))
        mcp.run(transport="streamable-http", host="0.0.0.0", port=port)
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
