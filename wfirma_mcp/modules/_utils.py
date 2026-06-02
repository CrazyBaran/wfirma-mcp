from __future__ import annotations


def conditions_payload(conditions: dict) -> dict:
    if not conditions:
        return {}
    if len(conditions) == 1:
        field, value = next(iter(conditions.items()))
        return {"condition": {"field": field, "operator": "eq", "value": str(value)}}
    return {
        "condition": [
            {"field": f, "operator": "eq", "value": str(v)}
            for f, v in conditions.items()
        ]
    }


def find_payload(page: int, limit: int, conditions: dict) -> dict:
    payload: dict = {"parameters": {"pagination": {"page": str(page), "limit": str(limit)}}}
    if conditions:
        payload["parameters"]["conditions"] = conditions_payload(conditions)
    return payload
