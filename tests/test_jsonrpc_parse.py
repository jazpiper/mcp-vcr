import pytest

from mcp_vcr.jsonrpc import parse_jsonrpc


def test_notification_shape():
    m = {"jsonrpc": "2.0", "method": "notifications/initialized"}
    pm = parse_jsonrpc(m)
    assert pm.type == "notification"
    assert pm.id is None


def test_request_shape():
    m = {"jsonrpc": "2.0", "id": "1", "method": "initialize", "params": {}}
    pm = parse_jsonrpc(m)
    assert pm.type == "request"
    assert pm.id == "1"


def test_response_shape_result():
    m = {"jsonrpc": "2.0", "id": "1", "result": {"ok": True}}
    pm = parse_jsonrpc(m)
    assert pm.type == "response"


def test_invalid_shape():
    with pytest.raises(Exception):
        parse_jsonrpc({"jsonrpc": "2.0", "foo": "bar"})
