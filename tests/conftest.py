"""Shared test fixtures.

Parsing tests run against cached HTML pages, so they are deterministic and need
no network. The fixture directory is ~4 MB gzipped and is excluded from released
sdists, so tests that need it skip when it is absent. Point FB_FIXTURES
elsewhere to use a different set.
"""
import gzip
import io
import json
import os

import pytest

import facebook_posts_details as fb

FIXTURES = os.environ.get(
    "FB_FIXTURES",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures"),
)


def _load_index():
    path = os.path.join(FIXTURES, "index.json")
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        index = json.load(f)
    # Paths are stored relative to the fixture directory so the checkout can move.
    for meta in index.values():
        meta["file"] = os.path.join(FIXTURES, os.path.basename(meta["file"]))
    return {k: v for k, v in index.items() if os.path.exists(v["file"])}


INDEX = _load_index()

needs_fixtures = pytest.mark.skipif(
    not INDEX, reason=f"no fixtures in {FIXTURES}; set FB_FIXTURES")


def read_fixture(name):
    """Return a cached page's HTML (fixtures are stored gzipped)."""
    path = INDEX[name]["file"]
    opener = gzip.open if path.endswith(".gz") else io.open
    with opener(path, "rt", encoding="utf-8") as f:
        return f.read()


@pytest.fixture
def page(monkeypatch):
    """Serve a named fixture instead of hitting the network.

    Patches every module that imported ``fetch_html`` by name, then returns the
    URL so the test reads like a real call.
    """
    def load(name):
        html = read_fixture(name)
        stub = lambda *a, **k: html  # noqa: E731
        monkeypatch.setattr(fb.http, "fetch_html", stub)
        monkeypatch.setattr(fb.posts, "fetch_html", stub)
        monkeypatch.setattr(fb.profiles, "fetch_html", stub)
        return INDEX[name]["url"]
    return load


@pytest.fixture
def pages(monkeypatch):
    """Serve several fixtures at once, keyed by URL (for with_profile tests)."""
    def load(*names):
        by_url = {INDEX[n]["url"]: read_fixture(n) for n in names}
        stub = lambda url, *a, **k: by_url.get(url)  # noqa: E731
        monkeypatch.setattr(fb.http, "fetch_html", stub)
        monkeypatch.setattr(fb.posts, "fetch_html", stub)
        monkeypatch.setattr(fb.profiles, "fetch_html", stub)
        return [INDEX[n]["url"] for n in names]
    return load
