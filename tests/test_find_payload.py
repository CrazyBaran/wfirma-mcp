import pytest
from lxml import etree

from wfirma_mcp.client import WfirmaClient
from wfirma_mcp.config import WfirmaConfig
from wfirma_mcp.modules._utils import (
    as_list,
    conditions_payload,
    find_payload,
    normalize_conditions,
    response_total,
)


@pytest.fixture
def client():
    return WfirmaClient(WfirmaConfig(access_key="a", secret_key="b", app_key="c"))


def test_limit_and_page_are_direct_children_of_parameters():
    assert find_payload(2, 5) == {"parameters": {"page": "2", "limit": "5"}}


def test_limit_reaches_xml_as_parameters_limit(client):
    """Regression: limit used to be nested under <pagination> and silently ignored."""
    xml = client._build_xml("invoices", find_payload(1, 1))
    root = etree.fromstring(xml)

    assert root.find("./invoices/parameters/limit").text == "1"
    assert root.find("./invoices/parameters/page").text == "1"
    assert root.find(".//pagination") is None


def test_fields_are_rendered_as_repeated_field_elements(client):
    payload = find_payload(1, 20, fields=["Contractor.id", "Contractor.account_number"])

    assert payload["parameters"]["fields"] == {
        "field": ["Contractor.id", "Contractor.account_number"]
    }

    root = etree.fromstring(client._build_xml("contractors", payload))
    rendered = [e.text for e in root.findall("./contractors/parameters/fields/field")]
    assert rendered == ["Contractor.id", "Contractor.account_number"]


def test_empty_fields_are_omitted():
    assert "fields" not in find_payload(1, 20, fields=[])["parameters"]
    assert "fields" not in find_payload(1, 20, fields=["", "  "])["parameters"]


def test_scalar_condition_defaults_to_eq():
    assert normalize_conditions({"name": "Firma ABC"}) == [
        {"field": "name", "operator": "eq", "value": "Firma ABC"}
    ]


def test_operator_dict_yields_one_condition_per_operator():
    assert normalize_conditions({"date": {"ge": "2026-01-01", "le": "2026-01-31"}}) == [
        {"field": "date", "operator": "ge", "value": "2026-01-01"},
        {"field": "date", "operator": "le", "value": "2026-01-31"},
    ]


def test_explicit_operator_value_form():
    assert normalize_conditions({"nip": {"operator": "in", "value": ["123", "456"]}}) == [
        {"field": "nip", "operator": "in", "value": "123,456"}
    ]


def test_valueless_operators_omit_value():
    assert normalize_conditions({"account_number": {"is not null": None}}) == [
        {"field": "account_number", "operator": "is not null"}
    ]


def test_list_of_conditions_is_accepted():
    assert normalize_conditions(
        [{"field": "date", "operator": "gt", "value": "2026-01-01"}]
    ) == [{"field": "date", "operator": "gt", "value": "2026-01-01"}]


def test_unknown_operator_is_rejected():
    with pytest.raises(ValueError, match="Unsupported condition operator"):
        normalize_conditions({"date": {"between": "x"}})


def test_conditions_payload_is_empty_when_no_conditions():
    assert conditions_payload({}) == {}
    assert conditions_payload(None) == {}
    assert "conditions" not in find_payload(1, 20)["parameters"]


def test_multiple_conditions_render_as_repeated_condition_elements(client):
    payload = find_payload(1, 20, {"date": {"ge": "2026-01-01", "le": "2026-01-31"}})
    root = etree.fromstring(client._build_xml("expenses", payload))

    conditions = root.findall("./expenses/parameters/conditions/condition")
    assert [c.find("operator").text for c in conditions] == ["ge", "le"]
    assert [c.find("value").text for c in conditions] == ["2026-01-01", "2026-01-31"]


def test_response_total_reads_parameters_total():
    assert response_total({"parameters": {"total": "42"}}) == 42
    assert response_total({"parameters": {}}) == 0
    assert response_total({}) == 0
    assert response_total({"parameters": {"total": "not a number"}}) == 0


def test_as_list_normalizes_xml_branches():
    assert as_list(None) == []
    assert as_list({"id": "1"}) == [{"id": "1"}]
    assert as_list([{"id": "1"}, {"id": "2"}]) == [{"id": "1"}, {"id": "2"}]
