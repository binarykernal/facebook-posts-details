#!/usr/bin/env python3
"""Quick test bench -- edit the values below and run:  python tools/quick_test.py

Nothing here is imported by the library; it exists so you can paste a URL in and
see what comes back without touching the command line.
"""

import json
import logging
import sys
from datetime import datetime

import facebook_posts_details as fb
from facebook_posts_details.cli import summarise

# ==========================================================================
# EDIT THESE
# ==========================================================================

#: The URL(s) to test. A single string, or a list of them.
URL = "https://www.facebook.com/reel/941309212326403"

#: "auto" guesses from the URL. Force it with "post" / "profile" / "about".
KIND = "auto"

#: For posts: also scrape the author's profile into the "user" key.
WITH_PROFILE = False

#: True prints a summary block per URL; False prints the full JSON.
SUMMARY = False

#: True logs progress and fetch retries to stderr.
VERBOSE = False

#: Known-good samples -- copy one into URL above.
SAMPLE_URLS = {
    "post":    "https://www.facebook.com/middlestumpcric/posts/pfbid02UgzMPp1nyS1gzQt9RNBG1AaiqJ1eZWAVSbt5rHkTw7jod5JLNCAD8USh1wkxVYGPl",
    "post2":   "https://www.facebook.com/surabhi.singh.9659/posts/pfbid0ca31LS7sUGxVx8JjJTtLkbcdXurfKU8VC6vLGGHo1NTE7MGwpMuTL4zeMfpuX6Ypl",
    "photo":   "https://www.facebook.com/photo/?fbid=1400544948836646&set=a.523475269876956",
    "reel":    "https://www.facebook.com/reel/941309212326403",
    "video":   "https://www.facebook.com/BJP4India/videos/x/842579778650608/",
    "story":   "https://www.facebook.com/story.php?story_fbid=1437850128380356&id=100064661470471",
    "profile": "https://www.facebook.com/harshmalhotrabjp",
    "page":    "https://www.facebook.com/BJP4India",
    "about":   "https://www.facebook.com/harshmalhotrabjp/about",
}

# ==========================================================================


def main():
    logging.basicConfig(
        level=logging.DEBUG if VERBOSE else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    urls = [URL] if isinstance(URL, str) else list(URL)
    failures = 0

    for url in urls:
        started = datetime.now()
        try:
            data = fb.scrape(url, KIND, with_profile=WITH_PROFILE)
        except Exception:
            logging.exception("scrape failed for %s", url)
            data = None
        failures += data is None

        print(f"\n=== {url}\n    ({KIND}, {datetime.now() - started})")
        print(summarise(data) if SUMMARY
              else json.dumps(data, indent=2, ensure_ascii=False))

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
