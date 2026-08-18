"""Scraping profiles, pages and About tabs."""
import pytest

import facebook_posts_details as fb
from conftest import INDEX, needs_fixtures, read_fixture

# ------------------------------------------------------------------ profiles

PROFILE_KEYS = {
    "url", "profile_id", "profile_id_number", "name", "bio", "category_name",
    "gender", "is_verified", "followers", "followers_text", "following",
    "following_text", "profile_pic", "cover_photo", "about_section", "photos",
}

PROFILE_FIXTURES = [n for n in ("profile_person", "profile_page", "profile_bjp",
                                "profile_zuck", "profile_php") if n in INDEX]


@needs_fixtures
@pytest.mark.parametrize("name", PROFILE_FIXTURES)
def test_profile_shape_is_stable(page, name):
    result = fb.profile_data(page(name))
    assert result is not None, f"{name} returned None"
    assert set(result) == PROFILE_KEYS, f"{name}: key set drifted"
    assert isinstance(result["is_verified"], bool)
    assert result["followers"] is None or isinstance(result["followers"], int)
    assert result["following"] is None or isinstance(result["following"], int)
    assert all(p for p in result["photos"]), "no None entries in photos"

    # about_section values are always lists of {"value", "url"} -- never a bare
    # string sometimes and a list other times.
    for section in result["about_section"].values():
        for entries in section.values():
            assert isinstance(entries, list)
            for entry in entries:
                assert set(entry) == {"value", "url"}


@needs_fixtures
def test_profile_known_values(page):
    if "profile_person" not in INDEX:
        pytest.skip("no profile fixture")
    result = fb.profile_data(page("profile_person"))
    assert result["name"] == "Harsh Malhotra"
    assert result["profile_id"] == "harshmalhotrabjp"
    assert result["profile_id_number"] == "100063754808468"
    assert result["is_verified"] is True
    assert result["gender"] == "MALE"
    assert result["followers"] == 63_000
    assert result["following"] == 41
    assert result["followers_text"] == "63K followers"


@needs_fixtures
def test_profile_about(page):
    if "profile_about" not in INDEX:
        pytest.skip("no about fixture")
    fields, other = fb.get_profile_about(page("profile_about"))
    assert fields["profile_email"] == [
        {"value": "harshdeepmalhotra@gmail.com", "url": None}]
    assert fields["category"] == [{"value": "Politician", "url": None}]
    assert [s["name"] for s in other] == ["Contact and basic info", "Page transparency"]
    for entries in fields.values():
        assert isinstance(entries, list)
        assert all(set(e) == {"value", "url"} for e in entries)
