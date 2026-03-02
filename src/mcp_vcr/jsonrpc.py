from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


JsonRpcType = Literal["request", "response", "notification"]


@dataclass(frozen=True)
class ParsedMessage:
    type: JsonRpcType
    id: str | int | None
    method: str | None
    payload: dict[str, Any]


def parse_jsonrpc(payload: dict[str, Any]) -> ParsedMessage:
    if payload.get("jsonrpc") != "2.0":
        raise ValueError("jsonrpc must be '2.0'")

    has_method = "method" in payload
    has_id = "id" in payload
    has_result = "result" in payload
    has_error = "error" in payload

    if has_method and not has_id:
        # notification
        return ParsedMessage(type="notification", id=None, method=str(payload.get("method")), payload=payload)

    if has_method and has_id:
        return ParsedMessage(type="request", id=payload.get("id"), method=str(payload.get("method")), payload=payload)

    if (has_result or has_error) and has_id:
        # response
        return ParsedMessage(type="response", id=payload.get("id"), method=None, payload=payload)

    raise ValueError("unrecognized JSON-RPC message shape")
