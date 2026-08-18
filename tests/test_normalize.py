"""Value normalisers: counts, timestamps, captions."""
import pytest

import facebook_posts_details as fb
from facebook_posts_details import normalize


@pytest.mark.parametrize("text,expected", [
    ("63K followers", 63_000),
    ("1.4M followers", 1_400_000),
    ("18M followers", 18_000_000),
    ("41 following", 41),
    ("1,234 followers", 1234),
    ("2B", 2_000_000_000),
    ("1.6K", 1_600),
    (None, None),
    ("no digits here", None),
    (42, 42),
])
def test_parse_count(text, expected):
    assert normalize._parse_count(text) == expected


@pytest.mark.parametrize("value,expected", [
    (5, 5),
    (5.9, 5),
    ("7", 7),
    (None, None),
    (True, None),      # a bool is not a count
    ([], None),
])
def test_to_int(value, expected):
    assert normalize._to_int(value) == expected


def test_to_iso():
    assert normalize._to_iso(1771662675) == "2026-02-21T08:31:15+00:00"
    assert normalize._to_iso(None) is None
    assert normalize._to_iso(0) is None


@pytest.mark.parametrize("caption", [
    "No photo description available.",
    "  No photo description available.  ",
    "No description available.",
    "",
    None,
])
def test_placeholder_captions_become_none(caption):
    assert normalize._image("http://x", caption)["caption"] is None


def test_real_caption_survives():
    image = normalize._image("http://x", "May be an image of a cat")
    assert image == {"url": "http://x", "caption": "May be an image of a cat"}


def test_about_entries_are_always_lists():
    bucket = {}
    normalize._add_about(bucket, "website", normalize._about_entry("a.com", "http://a"))
    normalize._add_about(bucket, "website", normalize._about_entry("b.com"))
    assert bucket == {"website": [
        {"value": "a.com", "url": "http://a"},
        {"value": "b.com", "url": None},
    ]}


# ---------------------------------------------------------- shared contracts

def test_empty_url_returns_none_not_crash():
    assert fb.post_data("") is None
    assert fb.profile_data("") is None
    # must stay a 2-tuple so callers can always unpack it
    assert fb.get_profile_about("") == ({}, [])


def test_fetch_failure_returns_none(monkeypatch):
    monkeypatch.setattr(fb.posts, "fetch_html", lambda *a, **k: None)
    monkeypatch.setattr(fb.profiles, "fetch_html", lambda *a, **k: None)
    assert fb.post_data("https://www.facebook.com/reel/1") is None
    assert fb.profile_data("https://www.facebook.com/zuck") is None
    assert fb.get_profile_about("https://www.facebook.com/zuck/about") == ({}, [])
