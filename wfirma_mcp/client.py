from __future__ import annotations

from typing import Any

import httpx
from lxml import etree

from wfirma_mcp.config import WfirmaConfig
from wfirma_mcp.exceptions import ERROR_MAP, WfirmaApiError


class WfirmaClient:
    def __init__(self, config: WfirmaConfig) -> None:
        self._config = config
        self._auth_headers: dict[str, str] = {
            "accessKey": config.access_key,
            "secretKey": config.secret_key,
            "appKey": config.app_key,
            "Content-Type": "application/xml",
        }
        if config.company_id:
            self._auth_headers["companyId"] = config.company_id

    def _build_xml(self, module: str, payload: dict) -> bytes:
        root = etree.Element("api")
        module_el = etree.SubElement(root, module)
        self._fill_element(module_el, payload.get(module, payload))
        return etree.tostring(root, xml_declaration=True, encoding="UTF-8")

    def _fill_element(self, parent: etree._Element, data: dict | Any) -> None:
        if not isinstance(data, dict):
            return
        for key, value in data.items():
            if isinstance(value, list):
                for item in value:
                    child = etree.SubElement(parent, key)
                    if isinstance(item, dict):
                        self._fill_element(child, item)
                    else:
                        child.text = str(item) if item is not None else ""
            elif isinstance(value, dict):
                child = etree.SubElement(parent, key)
                self._fill_element(child, value)
            else:
                child = etree.SubElement(parent, key)
                child.text = str(value) if value is not None else ""

    def _xml_to_dict(self, element: etree._Element) -> Any:
        if len(element) == 0:
            return element.text
        result: dict[str, Any] = {}
        for child in element:
            child_data = self._xml_to_dict(child)
            if child.tag in result:
                existing = result[child.tag]
                if not isinstance(existing, list):
                    result[child.tag] = [existing]
                result[child.tag].append(child_data)
            else:
                result[child.tag] = child_data
        return result

    def _prepare_request(
        self,
        module: str,
        action: str,
        entity_id: int | None = None,
        payload: dict | None = None,
    ) -> tuple[str, bytes]:
        """Build the (url, body) pair for an API call. Shared by call() and call_raw()."""
        url = f"{self._config.base_url}/{module}/{action}"
        if entity_id is not None:
            url = f"{url}/{entity_id}"

        # wFirma API requires entity_id in BOTH the URL path and the XML body.
        # For get/delete (no payload): build minimal body with just the id.
        # For edit (has payload): inject id into the entity dict in the body.
        entity_name = module.rstrip("s")  # invoices -> invoice, contractors -> contractor
        if entity_id is not None:
            if payload is None:
                payload = {entity_name: {"id": str(entity_id)}}
            elif entity_name in payload and isinstance(payload[entity_name], dict):
                # Rebuild rather than assign into the caller's dict, which would
                # leave the injected id behind in a payload they may reuse.
                payload = {
                    **payload,
                    entity_name: {"id": str(entity_id), **payload[entity_name]},
                }

        if payload:
            body = self._build_xml(module, payload)
        else:
            body = b'<?xml version="1.0" encoding="UTF-8"?><api></api>'

        return url, body

    async def call(
        self,
        module: str,
        action: str,
        entity_id: int | None = None,
        payload: dict | None = None,
    ) -> dict:
        url, body = self._prepare_request(module, action, entity_id, payload)

        try:
            async with httpx.AsyncClient() as http:
                response = await http.post(url, content=body, headers=self._auth_headers)
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise WfirmaApiError(f"HTTP {exc.response.status_code}") from exc

        root = etree.fromstring(response.content)
        status_el = root.find(".//status/code")
        status_code = status_el.text if status_el is not None else "UNKNOWN"

        if status_code != "OK":
            # Try <status><message> first, then <error><message>, then fall back to status code
            error_msg_el = root.find(".//status/message")
            if error_msg_el is None:
                error_msg_el = root.find(".//error/message")
            error_msg = error_msg_el.text if error_msg_el is not None else status_code
            exc_class = ERROR_MAP.get(status_code, WfirmaApiError)
            raise exc_class(error_msg)

        module_el = root.find(module)
        if module_el is None:
            return {}
        return self._xml_to_dict(module_el)

    async def call_raw(
        self,
        module: str,
        action: str,
        entity_id: int | None = None,
        payload: dict | None = None,
    ) -> bytes:
        """Like call(), but returns the raw response body instead of parsed XML.

        `documents/download` answers with the file itself (Content-Type
        application/pdf), so call() cannot be used - it would try to parse the
        PDF as XML. Failures on this endpoint are still reported as an XML
        status document, so that case is detected and raised like any other.
        """
        url, body = self._prepare_request(module, action, entity_id, payload)

        try:
            async with httpx.AsyncClient() as http:
                response = await http.post(url, content=body, headers=self._auth_headers)
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise WfirmaApiError(f"HTTP {exc.response.status_code}") from exc

        content = response.content

        # A binary payload is the success case; an XML body here means the API
        # rejected the request and is reporting why.
        stripped = content.lstrip()
        if stripped.startswith(b"<?xml") or stripped.startswith(b"<api"):
            try:
                root = etree.fromstring(content)
            except etree.XMLSyntaxError:
                return content
            status_el = root.find(".//status/code")
            if status_el is not None and status_el.text != "OK":
                status_code = status_el.text or "UNKNOWN"
                error_msg_el = root.find(".//status/message")
                if error_msg_el is None:
                    error_msg_el = root.find(".//error/message")
                error_msg = error_msg_el.text if error_msg_el is not None else status_code
                exc_class = ERROR_MAP.get(status_code, WfirmaApiError)
                raise exc_class(error_msg)

        return content
