"""Scraping posts, reels, videos, photos and stories."""
import pytest

import facebook_posts_details as fb
from conftest import INDEX, needs_fixtures, read_fixture  # noqa: F401

# --------------------------------------------------------------------- posts

POST_KEYS = {
    "url", "post_id", "post_type", "post_text", "publish_date", "publish_date_iso",
    "likes_count", "comments_count", "share_count", "views_count", "post_images",
    "video_url", "transcript", "name", "profile_url", "profile_image", "user",
}

POST_FIXTURES = [n for n in ("post_text_image", "photo", "reel_1", "reel_2",
                             "reel_counts", "video_bjp", "post_ncert",
                             "story_php") if n in INDEX]


@needs_fixtures
@pytest.mark.parametrize("name", POST_FIXTURES)
def test_post_shape_is_stable(page, name):
    result = fb.post_data(page(name))
    assert result is not None, f"{name} returned None"
    assert set(result) == POST_KEYS, f"{name}: key set drifted"
    assert result["user"] == {}, "user must be {} unless with_profile=True"

    for image in result["post_images"]:
        assert set(image) == {"url", "caption"}
        assert image["url"], "empty image url must never be emitted"
        assert image["caption"] not in fb.normalize._PLACEHOLDER_CAPTIONS

    for field in ("likes_count", "comments_count", "share_count", "views_count",
                  "publish_date"):
        assert result[field] is None or isinstance(result[field], int)

    if result["publish_date"]:
        assert result["publish_date_iso"]


@needs_fixtures
@pytest.mark.parametrize("name,expected", [
    ("post_text_image", {"post_type": "post", "name": "Middle Stump Cricket"}),
    ("photo", {"post_type": "photo", "name": "Middle Stump Cricket"}),
    ("reel_1", {"post_type": "reel", "name": "Mirchi Plus"}),
    ("video_bjp", {"post_type": "video"}),
    ("story_php", {"post_type": "story", "name": "Zee Business"}),
])
def test_post_known_values(page, name, expected):
    if name not in INDEX:
        pytest.skip(f"no fixture {name}")
    result = fb.post_data(page(name))
    for key, value in expected.items():
        assert result[key] == value


@needs_fixtures
def test_photo_page_is_fully_parsed(page):
    """Regression: the photo viewer used to yield post_images == [''] and no counts."""
    if "photo" not in INDEX:
        pytest.skip("no photo fixture")
    result = fb.post_data(page("photo"))
    assert result["post_text"]
    assert result["likes_count"] and result["likes_count"] > 0
    assert result["comments_count"] and result["comments_count"] > 0
    assert result["share_count"] and result["share_count"] > 0
    assert len(result["post_images"]) == 1
    assert result["post_images"][0]["url"].startswith("https://")
    assert result["post_images"][0]["caption"]


@needs_fixtures
@pytest.mark.parametrize("name,likes,comments,shares", [
    # Verified against what fb.com renders for each reel.
    ("reel_counts", 104_320, 292, 1_000),   # page shows 104K / 292 / 1K
    ("reel_1", 64_162, 401, 232),
    ("reel_2", 6_763, 53, 1_600),
])
def test_reel_counts_come_from_the_right_reel(page, name, likes, comments, shares):
    """Regression: reel pages preload the *next* reels in the viewer's feed.

    Each neighbour ships its own like/comment counts, and the old ``"==" in id``
    test could not tell them apart -- reel_counts reported nothing while its
    neighbours sat at 19-40 likes.
    """
    if name not in INDEX:
        pytest.skip(f"no fixture {name}")
    result = fb.post_data(page(name))
    assert result["likes_count"] == likes
    assert result["comments_count"] == comments
    assert result["share_count"] == shares


@needs_fixtures
def test_foreign_feed_payloads_are_rejected():
    """The neighbouring reels must be classified as not-ours."""
    if "reel_counts" not in INDEX:
        pytest.skip("no reel_counts fixture")
    html = read_fixture("reel_counts")
    ours = foreign = 0
    for payload in fb.iter_graphql_payloads(html):
        path = payload.get("path") or []
        if path[:1] == ["viewer"]:
            assert not fb.payloads._payload_is_ours(payload)
            foreign += 1
        elif path[:1] == ["video"]:
            assert fb.payloads._payload_is_ours(payload)
            ours += 1
    assert foreign >= 5, "expected preloaded feed neighbours in this fixture"
    assert ours >= 1


@needs_fixtures
def test_video_keeps_counts_from_decoy_blocks(page):
    """Regression: a later block naming UFI2ViewCountRenderer must not null these."""
    if "video_bjp" not in INDEX:
        pytest.skip("no video fixture")
    result = fb.post_data(page("video_bjp"))
    assert result["post_text"]
    assert result["likes_count"] == 2484
    assert result["comments_count"] == 419
    assert result["views_count"] == 80476
    assert result["transcript"]


@needs_fixtures
def test_with_profile_populates_user(pages):
    if "post_text_image" not in INDEX or "profile_page" not in INDEX:
        pytest.skip("needs post + profile fixtures")
    post_url, _ = pages("post_text_image", "profile_page")

    result = fb.post_data(post_url, with_profile=True)
    assert result["user"]["name"] == "Middle Stump Cricket"
    assert result["user"]["followers"] > 0


def test_user_is_empty_without_the_flag(pages):
    if "post_text_image" not in INDEX:
        pytest.skip("needs post fixture")
    post_url = pages("post_text_image")[0]
    assert fb.post_data(post_url)["user"] == {}
