from __future__ import annotations

from typing import Any, Iterable, Sequence

# Operators accepted by wFirma in <parameters><conditions><condition><operator>.
# Documented set (doc.wfirma.pl, "Konstruowanie zapytan find"): eq, ne, gt, lt,
# ge, le, like, not like, is null, is not null, in.
# "gte"/"lte" are undocumented but were already in use in this codebase and are
# accepted by the API, so they are passed through verbatim rather than rewritten.
CONDITION_OPERATORS = frozenset(
    {
        "eq",
        "ne",
        "gt",
        "lt",
        "ge",
        "le",
        "gte",
        "lte",
        "like",
        "not like",
        "is null",
        "is not null",
        "in",
    }
)

# Operators that take no <value> element.
_VALUELESS_OPERATORS = frozenset({"is null", "is not null"})


def _format_value(value: Any) -> str:
    """Render a condition value. Lists become comma-separated (for the 'in' operator)."""
    if isinstance(value, (list, tuple, set)):
        return ",".join(str(v) for v in value)
    return str(value)


def _condition(field: str, operator: Any, value: Any) -> dict:
    operator = str(operator).strip().lower()
    if operator not in CONDITION_OPERATORS:
        raise ValueError(
            f"Unsupported condition operator {operator!r}. "
            f"Allowed: {', '.join(sorted(CONDITION_OPERATORS))}."
        )
    condition: dict[str, str] = {"field": str(field), "operator": operator}
    if operator not in _VALUELESS_OPERATORS:
        condition["value"] = _format_value(value)
    return condition


def normalize_conditions(conditions: dict | Sequence[dict] | None) -> list[dict]:
    """Normalize the several accepted condition shapes into a list of API conditions.

    Accepted shapes:
      {"name": "Firma ABC"}                     -> name eq 'Firma ABC'
      {"date": {"ge": "2026-01-01",
                "le": "2026-01-31"}}            -> two conditions on 'date'
      {"nip": {"operator": "in",
               "value": ["123", "456"]}}        -> nip in (123,456)
      {"account_number": {"is not null": None}} -> account_number is not null
      [{"field": "date", "operator": "ge",
        "value": "2026-01-01"}, ...]            -> passed through, validated

    All conditions are combined with AND, which is the API default.
    """
    if not conditions:
        return []

    if isinstance(conditions, (list, tuple)):
        return [
            _condition(c["field"], c.get("operator", "eq"), c.get("value"))
            for c in conditions
        ]

    normalized: list[dict] = []
    for field, spec in conditions.items():
        if isinstance(spec, dict):
            if "operator" in spec or "value" in spec:
                normalized.append(
                    _condition(field, spec.get("operator", "eq"), spec.get("value"))
                )
            else:
                # {field: {operator: value, ...}} - one condition per operator,
                # which is how a range on a single field is expressed.
                for operator, value in spec.items():
                    normalized.append(_condition(field, operator, value))
        else:
            normalized.append(_condition(field, "eq", spec))
    return normalized


def conditions_payload(conditions: dict | Sequence[dict] | None) -> dict:
    normalized = normalize_conditions(conditions)
    if not normalized:
        return {}
    return {"condition": normalized}


def fields_payload(fields: Iterable[str] | None) -> dict:
    """Build <fields><field>...</field></fields>, the API's own response trimming."""
    if not fields:
        return {}
    names = [str(f) for f in fields if str(f).strip()]
    if not names:
        return {}
    return {"field": names}


def find_payload(
    page: int,
    limit: int,
    conditions: dict | Sequence[dict] | None = None,
    fields: Iterable[str] | None = None,
) -> dict:
    """Build the payload for a `find` action.

    `limit` and `page` belong directly under <parameters> - wFirma silently
    ignores unknown wrappers, so nesting them (as this used to do) meant every
    find returned the API default of 20 records.
    """
    parameters: dict[str, Any] = {}

    selected_fields = fields_payload(fields)
    if selected_fields:
        parameters["fields"] = selected_fields

    where = conditions_payload(conditions)
    if where:
        parameters["conditions"] = where

    parameters["page"] = str(page)
    parameters["limit"] = str(limit)

    return {"parameters": parameters}


def response_total(result: dict) -> int:
    """Read <parameters><total> from a find response. Returns 0 when absent."""
    parameters = result.get("parameters") or {}
    try:
        return int(parameters.get("total") or 0)
    except (TypeError, ValueError):
        return 0


def as_list(value: Any) -> list:
    """Normalize an XML-derived branch that may be a single dict, a list, or absent."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]
