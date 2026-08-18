"""URL parsing: profile ids, post ids and content types."""
import pytest

import facebook_posts_details as fb


@pytest.mark.parametrize("url,expected", [
    ("", ""),
    (None, ""),
    ("https://www.facebook.com/zuck", "zuck"),
    ("https://www.facebook.com/zuck/", "zuck"),
    ("https://www.facebook.com/profile.php?id=100064661470471", "100064661470471"),
    ("https://www.facebook.com/profile.php?id=100064661470471&sk=about", "100064661470471"),
    ("https://www.facebook.com/people/Some-Name/61551234567890/", "61551234567890"),
    ("https://www.facebook.com/pages/Some-Page/1234567890", "1234567890"),
    ("https://www.facebook.com/events/1234567890/", "1234567890"),
    ("https://www.facebook.com/", ""),
])
def test_profile_id_from_url(url, expected):
    assert fb.get_profile_id_from_url(url) == expected


@pytest.mark.parametrize("url,expected", [
    ("https://www.facebook.com/reel/1380035204152174", "1380035204152174"),
    ("https://www.facebook.com/photo/?fbid=1400544948836646&set=a.5234", "1400544948836646"),
    ("https://www.facebook.com/story.php?story_fbid=1437850128380356&id=1000646",
     "1437850128380356"),
    ("https://www.facebook.com/middlestumpcric/posts/pfbid02Ugz", "pfbid02Ugz"),
    # video URLs put a slugged title between the marker and the numeric id
    ("https://www.facebook.com/BJP4India/videos/some-long-title/842579778650608/",
     "842579778650608"),
    ("https://www.facebook.com/ncertofficial/posts/some-title/1221705206716319/",
     "1221705206716319"),
    (None, None),
])
def test_post_id_from_url(url, expected):
    assert fb.get_post_id_from_url(url) == expected


@pytest.mark.parametrize("url,expected", [
    ("https://www.facebook.com/reel/123", "reel"),
    ("https://www.facebook.com/BJP4India/videos/x/123/", "video"),
    ("https://www.facebook.com/photo/?fbid=1", "photo"),
    ("https://www.facebook.com/story.php?story_fbid=1&id=2", "story"),
    ("https://www.facebook.com/x/posts/pfbid1", "post"),
    (None, None),
])
def test_post_type_from_url(url, expected):
    assert fb.get_post_type_from_url(url) == expected


@pytest.mark.parametrize("url,expected", [
    ("https://www.facebook.com/reel/123", "post"),
    ("https://www.facebook.com/x/posts/pfbid1", "post"),
    ("https://www.facebook.com/story.php?story_fbid=1&id=2", "post"),
    ("https://www.facebook.com/zuck", "profile"),
    ("https://www.facebook.com/profile.php?id=4", "profile"),
])
def test_guess_kind(url, expected):
    assert fb._guess_kind(url) == expected


def test_scrape_rejects_unknown_kind():
    with pytest.raises(fb.InvalidURL, match="unknown kind") as excinfo:
        fb.scrape("https://www.facebook.com/zuck", kind="nonsense")
    assert excinfo.value.kind == "nonsense"


def test_invalid_url_is_still_a_value_error():
    """Subclassing ValueError keeps pre-hierarchy `except ValueError` working."""
    assert issubclass(fb.InvalidURL, ValueError)
    assert issubclass(fb.InvalidURL, fb.FacebookPostsDetailsError)
    with pytest.raises(ValueError):
        fb.scrape("https://www.facebook.com/zuck", kind="nonsense")
