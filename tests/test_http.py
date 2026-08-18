"""HTTP layer: proxy handling, browser profiles, retry behaviour."""
import pytest

import facebook_posts_details as fb
from facebook_posts_details import config, http


# ------------------------------------------------------------------ proxies

@pytest.mark.parametrize("given,expected", [
    (None, None),
    ("", None),
    ("1.2.3.4:8080", "http://1.2.3.4:8080"),
    ("user:pass@5.6.7.8:3128", "http://user:pass@5.6.7.8:3128"),
    ("http://a:b@host.com:9999", "http://a:b@host.com:9999"),
    ("socks5://h.example:1080", "socks5://h.example:1080"),
    ("  1.2.3.4:8080  ", "http://1.2.3.4:8080"),
])
def test_normalise_proxy(given, expected):
    result = http.normalise_proxy(given)
    if expected is None:
        assert result is None
    else:
        assert result == {"http": expected, "https": expected}


def test_normalise_proxy_assumes_http_scheme():
    """A scheme-less proxy is assumed HTTP; the port is left exactly as given."""
    assert http.normalise_proxy("1.2.3.4")["http"] == "http://1.2.3.4"
    assert http.normalise_proxy("u:p@1.2.3.4")["http"] == "http://u:p@1.2.3.4"


def test_normalise_proxy_passes_dicts_through():
    mapping = {"http": "http://x", "https": "http://y"}
    assert http.normalise_proxy(mapping) == mapping


def test_normalise_proxy_rejects_bad_types():
    with pytest.raises(TypeError):
        http.normalise_proxy(1234)


def test_no_static_proxy_configuration():
    """Proxies are per call only -- no module-level list or default port."""
    assert not hasattr(config, "PROXY_LIST")
    assert not hasattr(config, "PROXY_PORT")
    assert not hasattr(http, "get_proxy")


# ----------------------------------------------------------------- profiles

def test_every_profile_pairs_fingerprint_with_headers():
    """A TLS fingerprint is only convincing if the headers agree with it."""
    for profile in (config.chrome_profiles() + config.firefox_profiles()
                    + config.safari_profiles() + config.mobile_profiles()):
        ident = profile["client_identifier"]
        headers = profile["headers"]
        ua = headers["user-agent"]

        assert headers["accept"] and headers["accept-language"]

        if ident.startswith("chrome"):
            assert "Chrome/" in ua
            # the UA version must match the fingerprint's Chrome version
            assert ident.split("_")[1] == ua.split("Chrome/")[1].split(".")[0]
            assert "sec-ch-ua" in headers
        elif ident.startswith("firefox"):
            assert "Firefox/" in ua
            assert ident.split("_")[1] == ua.split("Firefox/")[1].split(".")[0]
            # sec-ch-ua is Chromium-only; sending it would contradict the handshake
            assert not any(h.startswith("sec-ch-ua") for h in headers)
        elif ident.startswith("safari"):
            assert "Safari/" in ua and "Chrome/" not in ua
            assert not any(h.startswith("sec-ch-ua") for h in headers)


def test_defaults_come_from_a_complete_set():
    """Defaults may be Chrome, Firefox or both -- but only sets measured at 8/8.

    Deliberately not pinned to one browser: widening the rotation is a supported
    change. What must hold is that nothing lossy leaks into the defaults.
    """
    assert config.BROWSER_PROFILES
    allowed = {p["headers"]["user-agent"]
               for p in config.chrome_profiles() + config.firefox_profiles()}
    for profile in config.BROWSER_PROFILES:
        assert profile["headers"]["user-agent"] in allowed, (
            f"{profile['client_identifier']} is not from a measured-complete set")


def test_defaults_are_desktop_only():
    """Phone User-Agents are served a much smaller page, so they must not be
    in the defaults -- see the measurements in config."""
    for profile in config.BROWSER_PROFILES + config.desktop_profiles():
        headers = profile["headers"]
        assert headers.get("sec-ch-ua-mobile", "?0") == "?0"
        assert "Android" not in headers["user-agent"]
        assert "iPhone" not in headers["user-agent"]


def test_desktop_profiles_are_chrome_plus_firefox():
    idents = [p["client_identifier"] for p in config.desktop_profiles()]
    assert any(i.startswith("chrome") for i in idents)
    assert any(i.startswith("firefox") for i in idents)


def test_mobile_profiles_are_actually_mobile():
    for profile in config.mobile_profiles():
        ua = profile["headers"]["user-agent"]
        assert ("Android" in ua or "iPhone" in ua)


def test_broken_identifier_not_offered():
    """cloudscraper fails the handshake; it must never appear in a profile."""
    everything = (config.chrome_profiles() + config.firefox_profiles()
                  + config.safari_profiles() + config.mobile_profiles())
    idents = {p["client_identifier"] for p in everything}
    assert not idents & set(config.BROKEN_IDENTIFIERS)
    assert not idents & set(config.THIN_IDENTIFIERS)


def test_profile_headers_merges_extra(monkeypatch):
    monkeypatch.setattr(config, "EXTRA_HEADERS", {"x-test": "1"})
    profile = config.BROWSER_PROFILES[0]
    headers = config.profile_headers(profile, {"accept-language": "hi-IN"})
    assert headers["x-test"] == "1"
    assert headers["accept-language"] == "hi-IN"
    assert headers["user-agent"] == profile["headers"]["user-agent"]
    # the profile itself must not be mutated
    assert "x-test" not in profile["headers"]


def test_empty_profiles_is_an_error(monkeypatch):
    monkeypatch.setattr(config, "BROWSER_PROFILES", [])
    with pytest.raises(RuntimeError, match="BROWSER_PROFILES is empty"):
        http._pick_profile()


# ------------------------------------------------------------------ fetching

class _Response:
    def __init__(self, status, text=""):
        self.status_code = status
        self.text = text


def test_fetch_html_retries_then_gives_up(monkeypatch):
    calls = []

    class _Session:
        def get(self, url, **kw):
            calls.append(kw)
            return _Response(429)

    monkeypatch.setattr(http, "_get_session", lambda ident: _Session())
    assert http.fetch_html("https://x", retries=3) is None
    assert len(calls) == 3


def test_fetch_html_returns_body_on_200(monkeypatch):
    class _Session:
        def get(self, url, **kw):
            return _Response(200, "<html>ok</html>")

    monkeypatch.setattr(http, "_get_session", lambda ident: _Session())
    assert http.fetch_html("https://x") == "<html>ok</html>"


def test_fetch_html_survives_transport_errors(monkeypatch):
    class _Session:
        def get(self, url, **kw):
            raise OSError("connection reset")

    monkeypatch.setattr(http, "_get_session", lambda ident: _Session())
    assert http.fetch_html("https://x", retries=2) is None


def _recording_session(seen):
    class _Session:
        def get(self, url, **kw):
            seen.append(kw["proxies"])
            return _Response(200, "ok")
    return lambda ident: _Session()


def test_proxy_is_forwarded_when_given(monkeypatch):
    seen = []
    monkeypatch.setattr(http, "_get_session", _recording_session(seen))
    http.fetch_html("https://x", proxy="2.2.2.2:2222")
    assert seen[0] == {"http": "http://2.2.2.2:2222",
                       "https": "http://2.2.2.2:2222"}


def test_no_proxy_means_direct(monkeypatch):
    """Without a proxy the request must go out with proxies=None."""
    seen = []
    monkeypatch.setattr(http, "_get_session", _recording_session(seen))
    http.fetch_html("https://x")
    assert seen[0] is None


def test_requests_style_dict_passes_through(monkeypatch):
    seen = []
    monkeypatch.setattr(http, "_get_session", _recording_session(seen))
    mapping = {"http": "http://a:1", "https": "https://b:2"}
    http.fetch_html("https://x", proxy=mapping)
    assert seen[0] == mapping


def test_forced_profile_is_used(monkeypatch):
    seen = []

    class _Session:
        def get(self, url, **kw):
            seen.append(kw["headers"])
            return _Response(200, "ok")

    monkeypatch.setattr(http, "_get_session", lambda ident: _Session())
    forced = config.firefox_profiles()[0]
    http.fetch_html("https://x", profile=forced)
    assert seen[0]["user-agent"] == forced["headers"]["user-agent"]


def test_empty_url_short_circuits():
    assert http.fetch_html("") is None
    assert http.fetch_html(None) is None


def test_timeout_and_retries_default_to_config(monkeypatch):
    seen = []

    class _Session:
        def get(self, url, **kw):
            seen.append(kw["timeout"])
            return _Response(200, "ok")

    monkeypatch.setattr(http, "_get_session", lambda ident: _Session())
    monkeypatch.setattr(config, "DEFAULT_TIMEOUT", 7)
    http.fetch_html("https://x")
    assert seen[0] == 7


def test_public_functions_accept_proxy(monkeypatch):
    """proxy must reach fetch_html from every entry point."""
    import inspect
    for fn in (fb.post_data, fb.profile_data, fb.get_profile_about,
               fb.profile_about, fb.scrape):
        assert "proxy" in inspect.signature(fn).parameters, fn.__name__
