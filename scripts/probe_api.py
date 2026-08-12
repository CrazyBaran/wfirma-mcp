#!/usr/bin/env python3
"""Read-only discovery probe against the live wFirma API.

doc.wfirma.pl documents only a subset of the modules the API actually serves, so
the only reliable way to learn whether a module exists is to ask for it. This
script sends `<module>/find` with limit 1 and reports the raw status code:

    OK                    -> module exists and is readable
    CONTROLLER NOT FOUND  -> module does not exist
    ACCESS DENIED         -> module exists but the API key lacks the scope

Every request here is a read. Nothing is created, edited or deleted.

Note on the request envelope: <parameters> only takes effect when nested inside
the module element, exactly as client.py builds it:

    <api><contractors><parameters>...</parameters></contractors></api>

Sent directly under <api>, the whole block - conditions, limit and fields alike -
is silently ignored and the call still reports OK, which makes any conclusion
drawn from it worthless.

Usage:
    uv run python scripts/probe_api.py                     # module discovery only
    uv run python scripts/probe_api.py --contractor-id ID  # also inspect one contractor
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

import httpx
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wfirma_mcp.config import load_config  # noqa: E402

# Live responses carry Polish company names, and the default Windows console
# codepage (cp1252) cannot encode them - printing one aborts the whole probe.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Candidate module names. The documented ones are included as controls: if a
# control comes back anything other than OK, the credentials or scopes are the
# problem, not the module name.
CANDIDATE_MODULES = [
    # controls (documented)
    "contractors",
    "payment_cashboxes",
    "payments",
    # gap 1: contractor bank accounts
    "contractor_accounts",
    "contractor_account",
    "contractor_bank_accounts",
    # gap 2: bank module (START >> PLATNOSCI >> BANK)
    "bank_accounts",
    "bank_transactions",
    "bank_operations",
    "bank_statements",
    "bank_documents",
    "bank_imports",
    "banks",
    "transactions",
    "payment_transactions",
    "payment_cashbox_documents",
    "payment_documents",
    "cashboxes",
    "statements",
    "imports",
]

# Fields probes: ask contractors/find for columns of a related model.
#
# An unknown field is NOT rejected - the API answers OK and returns zero
# records. So status alone proves nothing; the discriminator is the record
# count, and the garbage entry below is the control that calibrates it. A probe
# returning as many records as the baseline means the field resolved; a probe
# matching the garbage control (zero records) means it did not.
FIELD_PROBES = {
    "baseline, no fields": None,
    "flat account_number in find": ["Contractor.id", "Contractor.name", "Contractor.account_number"],
    "ContractorAccount relation": ["Contractor.id", "ContractorAccount.number"],
    "ContractorAccount.is_main_number": ["Contractor.id", "ContractorAccount.is_main_number"],
    "GARBAGE.bogus_field (control)": ["Contractor.id", "GARBAGE.bogus_field"],
}


def build_find_body(module: str, limit: int = 1, fields: list[str] | None = None) -> bytes:
    """Build a find request. <parameters> must sit inside the module element."""
    parameters = ""
    if fields:
        rendered = "".join(f"<field>{f}</field>" for f in fields)
        parameters += f"<fields>{rendered}</fields>"
    parameters += f"<limit>{limit}</limit><page>1</page>"
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f"<api><{module}><parameters>{parameters}</parameters></{module}></api>"
    ).encode()


def status_of(body: bytes) -> tuple[str, str]:
    """Return (status code, short detail) from a wFirma XML response."""
    try:
        root = etree.fromstring(body)
    except etree.XMLSyntaxError:
        return "UNPARSEABLE", body[:200].decode("utf-8", "replace")
    code_el = root.find(".//status/code")
    code = code_el.text if code_el is not None else "NO_STATUS"
    message_el = root.find(".//status/message") or root.find(".//error/message")
    detail = message_el.text if message_el is not None else ""
    return code or "EMPTY", detail or ""


async def post(http: httpx.AsyncClient, config, path: str, body: bytes) -> httpx.Response:
    headers = {
        "accessKey": config.access_key,
        "secretKey": config.secret_key,
        "appKey": config.app_key,
        "Content-Type": "application/xml",
    }
    if config.company_id:
        headers["companyId"] = config.company_id
    return await http.post(f"{config.base_url}/{path}", content=body, headers=headers)


async def probe_modules(http, config) -> dict[str, dict]:
    results: dict[str, dict] = {}
    print("== Module discovery (<module>/find, limit 1) ==")
    for module in CANDIDATE_MODULES:
        try:
            response = await post(http, config, f"{module}/find", build_find_body(module))
        except httpx.HTTPError as exc:
            results[module] = {"status": "TRANSPORT ERROR", "detail": str(exc)}
            print(f"  {module:28} TRANSPORT ERROR  {exc}")
            continue
        code, detail = status_of(response.content)
        branches: list[str] = []
        if code == "OK":
            container = etree.fromstring(response.content).find(f".//{module}")
            if container is not None:
                branches = sorted({child.tag for child in container})
        results[module] = {
            "http": response.status_code,
            "status": code,
            "detail": detail,
            "branches": branches,
        }
        print(f"  {module:28} {code:20} {detail}")
        # Keep well clear of the API rate limits.
        await asyncio.sleep(0.4)
    return results


async def probe_fields(http, config) -> dict[str, dict]:
    results: dict[str, dict] = {}
    print("\n== fields parameter probes on contractors/find (2 records requested) ==")
    print("   resolved = field exists; empty = rejected, same as the garbage control")
    for label, fields in FIELD_PROBES.items():
        response = await post(http, config, "contractors/find", build_find_body("contractors", 2, fields))
        code, detail = status_of(response.content)
        root = etree.fromstring(response.content)
        records = root.findall(".//contractors/contractor")
        returned = [child.tag for child in records[0]] if records else []
        verdict = "resolved" if records else "EMPTY -> field not queryable"
        results[label] = {
            "fields": fields,
            "status": code,
            "detail": detail,
            "records": len(records),
            "returned_fields": returned,
            "verdict": verdict,
        }
        print(f"  {label:34} {code:6} records={len(records)}  {verdict}")
        print(f"    -> returned columns ({len(returned)}): {', '.join(returned[:12])}"
              f"{' ...' if len(returned) > 12 else ''}")
        await asyncio.sleep(0.4)
    return results


async def probe_limit(http, config) -> dict:
    print("\n== limit honoured? (contractors/find, limit 1 vs limit 3) ==")
    out = {}
    for limit in (1, 3):
        response = await post(http, config, "contractors/find", build_find_body("contractors", limit))
        root = etree.fromstring(response.content)
        returned = len(root.findall(".//contractors/contractor"))
        reported = root.find(".//contractors/parameters/limit")
        out[limit] = {
            "returned": returned,
            "reported_limit": reported.text if reported is not None else None,
        }
        print(f"  limit={limit}: {returned} record(s) returned, API echoed limit="
              f"{out[limit]['reported_limit']}")
        await asyncio.sleep(0.4)
    return out


async def probe_contractor(http, config, contractor_id: int) -> dict:
    print(f"\n== contractors/get/{contractor_id} shape ==")
    # wFirma wants the id in the body as well as the URL.
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f"<api><contractors><contractor><id>{contractor_id}</id></contractor></contractors></api>"
    ).encode()
    response = await post(http, config, f"contractors/get/{contractor_id}", body)
    code, detail = status_of(response.content)
    body = response.content.decode("utf-8", "replace")
    if code == "OK":
        root = etree.fromstring(response.content)
        contractor = root.find(".//contractors/contractor")
        keys = [child.tag for child in contractor] if contractor is not None else []
        print(f"  status {code}; top-level branches: {', '.join(keys)}")
    else:
        print(f"  status {code} {detail}")
    print(f"    -> {body[:1500]}")
    return {"status": code, "detail": detail, "body": body}


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contractor-id", type=int, default=None,
                        help="inspect one contractor's full response shape")
    parser.add_argument("--out", default="probe_results.json",
                        help="where to write the raw results")
    args = parser.parse_args()

    config = load_config()
    report: dict = {}

    async with httpx.AsyncClient(timeout=60) as http:
        report["modules"] = await probe_modules(http, config)
        report["limit"] = await probe_limit(http, config)
        report["fields"] = await probe_fields(http, config)
        if args.contractor_id:
            report["contractor"] = await probe_contractor(http, config, args.contractor_id)

    Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRaw results written to {args.out}")

    existing = [m for m, r in report["modules"].items() if r.get("status") == "OK"]
    print(f"Modules that answered OK: {', '.join(existing) or '(none)'}")


if __name__ == "__main__":
    asyncio.run(main())
