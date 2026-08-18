"""Open Graph / meta tag parsing."""
import pytest

import facebook_posts_details as fb
from conftest import INDEX, needs_fixtures, read_fixture

# ----------------------------------------------------------------- meta tags

@pytest.mark.parametrize("title,expected", [
    ("104K reactions · 1K shares | text | Author",
     {"reactions": 104_000, "shares": 1_000}),
    ("9.4M views · 64K reactions | So pretty | Mirchi Plus",
     {"views": 9_400_000, "reactions": 64_000}),
    ("80K views · 2.4K reactions | text", {"views": 80_000, "reactions": 2_400}),
    ("292 comments · 1,024 shares | t", {"comments": 292, "shares": 1_024}),
    ("Middle Stump Cricket", {}),
    (None, {}),
    # digits after the first "|" belong to the caption, not the stats
    ("Zee Business | 5000 rupees and 20 views", {}),
])
def test_og_title_stats(title, expected):
    assert fb.meta._og_title_stats(title) == expected


@pytest.mark.parametrize("title,expected", [
    ("104K reactions · 1K shares | text | Sucha Shooter", "Sucha Shooter"),
    ("Middle Stump Cricket", "Middle Stump Cricket"),
    ("9.4M views · 64K reactions", None),   # stats only, no name present
    ("", None),
    (None, None),
])
def test_og_title_author(title, expected):
    assert fb.meta._og_title_author(title) == expected


def test_og_description_bio():
    assert fb.meta._og_description_bio(
        "Mark Zuckerberg. 121,267,910 likes · 1,066,859 talking about this. "
        "Bringing the world closer together."
    ) == "Bringing the world closer together."
    assert fb.meta._og_description_bio(
        "BJP. 18,866,771 likes · 4,754,638 talking about this · 2,142,070 were here. Party."
    ) == "Party."
    assert fb.meta._og_description_bio(None) is None


def test_parse_meta_tags_handles_missing_head():
    assert fb.parse_meta_tags("") == {}
    assert fb.parse_meta_tags("<html><body>no head</body></html>") == {}
    tags = fb.parse_meta_tags(
        '<head><meta content="hello &amp; bye" property="og:title">'
        '<meta name="description" content="d"></head>')
    # attribute order is reversed in the first tag on purpose
    assert tags["og:title"] == "hello & bye"
    assert tags["description"] == "d"


@needs_fixtures
@pytest.mark.parametrize("name", list(INDEX))
def test_meta_tags_present_on_every_page(name):
    tags = fb.parse_meta_tags(read_fixture(name))
    assert tags, f"{name}: no meta tags parsed"
    assert any(k.startswith("og:") or k == "description" for k in tags)


@needs_fixtures
@pytest.mark.parametrize("name,views", [
    ("reel_1", 9_400_000),
    ("reel_2", 250_000),
])
def test_reel_views_come_from_og_title(page, name, views):
    """Reels expose no play count in the payloads -- og:title is the only source."""
    if name not in INDEX:
        pytest.skip(f"no fixture {name}")
    assert fb.post_data(page(name))["views_count"] == views


@needs_fixtures
def test_meta_never_overrides_payload_values(page):
    """og:description is truncated to ~200 chars; the full text must survive."""
    if "post_ncert" not in INDEX:
        pytest.skip("no post_ncert fixture")
    truncated = fb.parse_meta_tags(read_fixture("post_ncert"))["og:description"]
    result = fb.post_data(page("post_ncert"))
    assert len(truncated) < 250
    assert len(result["post_text"]) > 1000
    assert result["post_text"] != truncated
    assert result["likes_count"] == 71   # exact payload count, not a rounded one


@needs_fixtures
@pytest.mark.parametrize("name,fb_id", [
    ("profile_person", "100063754808468"),
    ("profile_page", "100066434634352"),
    ("profile_zuck", "4"),
    ("profile_php", "100064661470471"),
])
def test_profile_id_number_from_app_link(page, name, fb_id):
    """al:ios:url carries fb://profile/<id> -- exact, and present on every profile."""
    if name not in INDEX:
        pytest.skip(f"no fixture {name}")
    assert fb.profile_data(page(name))["profile_id_number"] == fb_id
