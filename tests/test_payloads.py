"""Reading the embedded GraphQL payloads."""
import pytest

import facebook_posts_details as fb
from conftest import INDEX, needs_fixtures, read_fixture


@needs_fixtures
@pytest.mark.parametrize("name", list(INDEX))
def test_every_script_block_is_valid_json(page, name):
    html = read_fixture(name)
    blocks = list(fb.payloads._iter_script_blocks(html))
    assert blocks, f"{name}: no script blocks found"
    assert all(fb.payloads._loads(b) is not None for b in blocks)


@needs_fixtures
@pytest.mark.parametrize("name", list(INDEX))
def test_graphql_payload_envelope(name):
    """Payloads always look like {data, extensions, ...} -- the documented shape."""
    for payload in fb.iter_graphql_payloads(read_fixture(name)):
        assert "data" in payload
        assert set(payload) <= {"data", "extensions", "label", "path", "errors"}


# ------------------------------------------------------------ tree helpers

def test_find_parent_returns_first_preorder_match():
    """Early exit must land on the same node a full document-order scan would."""
    tree = {"a": [{"t": "X", "v": 1}, {"t": "X", "v": 2}]}
    found = fb.find_parent(tree, "t", "X")
    assert found is tree["a"][0]
    assert found["v"] == 1
    assert fb.find_parent(tree, "t", "MISSING") is None


def test_find_parent_matches_at_the_root():
    root = {"t": "X"}
    assert fb.find_parent(root, "t", "X") is root


@pytest.mark.parametrize("tree,key,expected", [
    ({"a": {"b": {"c": 1}}}, "c", 1),
    ({"a": {"b": {"c": 1}}}, "missing", None),
    ({"n": [1, 2, {"deep": {"t": "X"}}]}, "t", "X"),
    ([], "c", None),
    ({}, "c", None),
])
def test_find_key_value(tree, key, expected):
    assert fb.find_key_value(tree, key) == expected


def test_dig_never_raises():
    dig = fb.payloads._dig
    assert dig({"a": {"b": 1}}, "a", "b") == 1
    assert dig({"a": None}, "a", "b") is None
    assert dig(None, "a") is None
    assert dig({"a": "string"}, "a", "b") is None
    assert dig({"a": {}}, "a", "b", default="x") == "x"


def test_loads_returns_none_on_bad_json():
    assert fb.payloads._loads("{not json") is None
    assert fb.payloads._loads('{"a": 1}') == {"a": 1}


def test_iter_script_blocks_ignores_unmarked_scripts():
    html = (
        '<script type="application/json">{"no":"marker"}</script>'
        '<script type="application/json" data-content-len="5">{"yes":1}</script>'
        '<script>var x = "data-content-len";</script>'
    )
    assert list(fb.payloads._iter_script_blocks(html)) == ['{"yes":1}']
