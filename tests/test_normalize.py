import json

from mcp_vcr.normalize import dumps_canonical


def test_dumps_canonical_stable_order():
    a = {"b": 1, "a": {"d": 2, "c": 3}}
    s = dumps_canonical(a)
    assert s == '{"a":{"c":3,"d":2},"b":1}'
    # stable under round-trip
    assert dumps_canonical(json.loads(s)) == s
