import pytest
import respx
import httpx
from lxml import etree

from wfirma_mcp.config import WfirmaConfig
from wfirma_mcp.client import WfirmaClient
from wfirma_mcp.exceptions import WfirmaAuthError, WfirmaNotFoundError, WfirmaApiError


@pytest.fixture
def config():
    return WfirmaConfig(
        access_key="acc",
        secret_key="sec",
        app_key="app",
        company_id="99",
    )


@pytest.fixture
def client(config):
    return WfirmaClient(config)


@respx.mock
async def test_call_sends_correct_url_and_headers(client):
    route = respx.post("https://api2.wfirma.pl/invoices/find").mock(
        return_value=httpx.Response(
            200,
            content=b'<?xml version="1.0"?><api><status><code>OK</code></status><invoices></invoices></api>',
        )
    )

    await client.call("invoices", "find")

    assert route.called
    request = route.calls[0].request
    assert request.headers["accessKey"] == "acc"
    assert request.headers["secretKey"] == "sec"
    assert request.headers["appKey"] == "app"
    assert request.headers["companyId"] == "99"


@respx.mock
async def test_call_includes_entity_id_in_url(client):
    route = respx.post("https://api2.wfirma.pl/invoices/get/123").mock(
        return_value=httpx.Response(
            200,
            content=b'<?xml version="1.0"?><api><status><code>OK</code></status><invoices><invoice><id>123</id></invoice></invoices></api>',
        )
    )

    result = await client.call("invoices", "get", entity_id=123)

    assert route.called
    assert result == {"invoice": {"id": "123"}}


@respx.mock
async def test_call_serializes_payload_to_xml(client):
    route = respx.post("https://api2.wfirma.pl/invoices/add").mock(
        return_value=httpx.Response(
            200,
            content=b'<?xml version="1.0"?><api><status><code>OK</code></status><invoices><invoice><id>1</id></invoice></invoices></api>',
        )
    )

    await client.call("invoices", "add", payload={"invoice": {"payment_method": "transfer"}})

    body = route.calls[0].request.content
    root = etree.fromstring(body)
    assert root.find(".//invoice/payment_method").text == "transfer"


@respx.mock
async def test_call_raises_auth_error(client):
    respx.post("https://api2.wfirma.pl/invoices/find").mock(
        return_value=httpx.Response(
            200,
            content=b'<?xml version="1.0"?><api><status><code>AUTH_FAILED</code></status><error><message>Bad credentials</message></error></api>',
        )
    )

    with pytest.raises(WfirmaAuthError, match="Bad credentials"):
        await client.call("invoices", "find")


@respx.mock
async def test_call_raises_not_found_error(client):
    respx.post("https://api2.wfirma.pl/invoices/get/999").mock(
        return_value=httpx.Response(
            200,
            content=b'<?xml version="1.0"?><api><status><code>NOT_FOUND</code></status><error><message>Not found</message></error></api>',
        )
    )

    with pytest.raises(WfirmaNotFoundError):
        await client.call("invoices", "get", entity_id=999)


@respx.mock
async def test_call_raises_api_error_for_unknown_code(client):
    respx.post("https://api2.wfirma.pl/invoices/find").mock(
        return_value=httpx.Response(
            200,
            content=b'<?xml version="1.0"?><api><status><code>FATAL_EXCEPTION</code></status></api>',
        )
    )

    with pytest.raises(WfirmaApiError):
        await client.call("invoices", "find")


@respx.mock
async def test_call_raises_api_error_on_http_5xx(client):
    respx.post("https://api2.wfirma.pl/invoices/find").mock(
        return_value=httpx.Response(500, content=b"Internal Server Error")
    )

    with pytest.raises(WfirmaApiError):
        await client.call("invoices", "find")


def test_dict_to_xml_nested(client):
    xml_bytes = client._build_xml("invoices", {"invoice": {"name": "Test", "amount": "100"}})
    root = etree.fromstring(xml_bytes)
    assert root.tag == "api"
    assert root.find(".//invoices/invoice/name").text == "Test"
    assert root.find(".//invoices/invoice/amount").text == "100"


def test_xml_to_dict_multiple_elements(client):
    xml = b"""<invoices>
      <invoice><id>1</id><name>A</name></invoice>
      <invoice><id>2</id><name>B</name></invoice>
    </invoices>"""
    root = etree.fromstring(xml)
    result = client._xml_to_dict(root)
    assert isinstance(result["invoice"], list)
    assert len(result["invoice"]) == 2
    assert result["invoice"][0]["id"] == "1"
