"""End-to-end tests against facebook.com.

These are the only tests that touch the network, and the only ones that can fail
because Facebook changed something rather than because this package did.

    pytest -m network
    pytest -m 'not network'     # the default CI run

Counts move constantly, so these assert shape and plausibility, never exact
numbers -- that is what the cached fixtures are for.
"""
import pytest

import facebook_posts_details as fb

pytestmark = pytest.mark.network

REEL = "https://www.facebook.com/reel/941309212326403"
POST = ("https://www.facebook.com/middlestumpcric/posts/"
        "pfbid02UgzMPp1nyS1gzQt9RNBG1AaiqJ1eZWAVSbt5rHkTw7jod5JLNCAD8USh1wkxVYGPl")
PHOTO = "https://www.facebook.com/photo/?fbid=1400544948836646&set=a.523475269876956"
PROFILE = "https://www.facebook.com/zuck"


def test_reel_is_complete():
    data = fb.post_data(REEL)
    assert data is not None
    assert data["post_type"] == "reel"
    assert data["post_id"] == "941309212326403"
    assert data["name"]
    assert data["post_text"]
    assert data["video_url"]
    assert data["publish_date"] and data["publish_date_iso"]
    for field in ("likes_count", "comments_count", "share_count"):
        assert isinstance(data[field], int) and data[field] > 0, field


def test_post_is_complete():
    data = fb.post_data(POST)
    assert data is not None
    assert data["post_type"] == "post"
    assert data["post_text"] and data["name"]
    assert data["post_images"] and data["post_images"][0]["url"].startswith("https://")
    assert isinstance(data["likes_count"], int) and data["likes_count"] > 0


def test_photo_page_yields_counts_and_image():
    """The photo viewer has no CometStorySections tree; it must still parse."""
    data = fb.post_data(PHOTO)
    assert data is not None
    assert data["post_type"] == "photo"
    assert data["post_text"]
    assert len(data["post_images"]) == 1
    assert isinstance(data["likes_count"], int) and data["likes_count"] > 0


def test_profile_is_complete():
    data = fb.profile_data(PROFILE)
    assert data is not None
    assert data["name"] == "Mark Zuckerberg"
    assert data["profile_id_number"] == "4"       # from fb://profile/<id>
    assert data["is_verified"] is True
    assert isinstance(data["followers"], int) and data["followers"] > 1_000_000
    assert data["bio"] and data["profile_pic"]


def test_with_profile_attaches_the_author():
    data = fb.post_data(REEL, with_profile=True)
    assert data is not None
    assert data["user"], "with_profile=True must populate 'user'"
    assert data["user"]["name"]
    assert data["user"]["url"] == data["profile_url"]


def test_scrape_dispatches_on_the_url():
    assert fb.scrape(REEL)["post_type"] == "reel"
    assert "followers" in fb.scrape(PROFILE)


def test_unreachable_proxy_returns_none_not_traceback():
    assert fb.post_data(REEL, proxy="127.0.0.1:9", retries=1) is None


@pytest.mark.parametrize("profiles", ["chrome_profiles", "firefox_profiles"])
def test_each_default_browser_family_gets_a_complete_page(monkeypatch, profiles):
    """Both families in the default rotation must return the same full data."""
    monkeypatch.setattr(fb.config, "BROWSER_PROFILES",
                        getattr(fb.config, profiles)())
    data = fb.post_data(REEL)
    assert data is not None
    for field in ("likes_count", "comments_count", "share_count",
                  "video_url", "publish_date"):
        assert data[field] is not None, f"{profiles} lost {field}"
