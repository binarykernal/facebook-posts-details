"""Benchmark every tls_client identifier against Facebook.

Scores on data completeness, not just HTTP 200 -- some fingerprints get served a
stripped page that parses to far fewer fields.
"""
import json, os, sys, time
import tls_client
from tls_client.config import TLSClientConfig

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import facebook_posts_details as fb

IDENTIFIERS = [
    "chrome_103", "chrome_104", "chrome_105", "chrome_106", "chrome_107",
    "chrome_108", "chrome_109", "chrome_110", "chrome_111", "chrome_112",
    "chrome_116_PSK", "chrome_116_PSK_PQ", "chrome_117", "chrome_120",
    "chrome_124", "chrome_131", "chrome_131_PSK", "chrome_133", "chrome_133_PSK",
    "safari_15_6_1", "safari_16_0",
    "safari_ios_15_5", "safari_ios_15_6", "safari_ios_16_0", "safari_ios_17_0",
    "safari_ios_18_0", "safari_ipad_15_6",
    "firefox_102", "firefox_104", "firefox_105", "firefox_106", "firefox_108",
    "firefox_110", "firefox_117", "firefox_120", "firefox_123", "firefox_132",
    "firefox_133", "firefox_135",
    "opera_89", "opera_90", "opera_91",
    "okhttp4_android_7", "okhttp4_android_8", "okhttp4_android_9",
    "okhttp4_android_10", "okhttp4_android_11", "okhttp4_android_12",
    "okhttp4_android_13",
    "zalando_ios_mobile", "zalando_android_mobile",
    "nike_ios_mobile", "nike_android_mobile",
    "mms_ios", "mms_ios_2", "mms_ios_3",
    "mesh_ios", "mesh_ios_1", "mesh_ios_2",
    "mesh_android", "mesh_android_1", "mesh_android_2",
    "confirmed_ios", "confirmed_android", "cloudscraper",
]

CHROME_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36")
HEADERS = {
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,"
              "image/webp,image/apng,*/*;q=0.8",
    "accept-language": "en-US,en;q=0.9",
    "sec-fetch-dest": "document", "sec-fetch-mode": "navigate",
    "sec-fetch-site": "none", "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
    "user-agent": CHROME_UA,
}

# (name, url, kind, fields that must be non-empty for a complete result)
TARGETS = [
    ("reel", "https://www.facebook.com/reel/941309212326403", "post",
     ["post_text", "name", "likes_count", "comments_count", "share_count",
      "video_url", "post_images", "publish_date"]),
    ("post", "https://www.facebook.com/middlestumpcric/posts/pfbid02UgzMPp1nyS1gzQt9RNBG1AaiqJ1eZWAVSbt5rHkTw7jod5JLNCAD8USh1wkxVYGPl",
     "post", ["post_text", "name", "likes_count", "comments_count", "share_count",
              "post_images", "publish_date"]),
    ("profile", "https://www.facebook.com/BJP4India", "profile",
     ["name", "followers", "profile_pic", "bio", "profile_id_number",
      "category_name", "photos"]),
]


def fetch(ident, url):
    s = tls_client.Session(config=TLSClientConfig(
        client_identifier=ident, random_tls_extension_order=True))
    return s.get(url, headers=HEADERS, timeout=25)


def score_one(ident, url, kind, fields):
    try:
        r = fetch(ident, url)
    except Exception as e:
        return {"status": "ERR", "err": f"{type(e).__name__}: {str(e)[:60]}",
                "got": 0, "want": len(fields), "kb": 0, "blocks": 0}
    out = {"status": r.status_code, "kb": len(r.text) // 1024,
           "blocks": r.text.count("data-content-len"),
           "got": 0, "want": len(fields), "err": ""}
    if r.status_code != 200:
        return out
    try:
        fb.posts.fetch_html = lambda *a, **k: r.text
        fb.profiles.fetch_html = lambda *a, **k: r.text
        data = fb.post_data(url) if kind == "post" else fb.profile_data(url)
        if data:
            out["got"] = sum(1 for f in fields if data.get(f) not in (None, "", [], {}))
    except Exception as e:
        out["err"] = f"parse {type(e).__name__}: {str(e)[:50]}"
    return out


def main():
    results = {}
    total = len(IDENTIFIERS)
    for i, ident in enumerate(IDENTIFIERS, 1):
        rows = {}
        for name, url, kind, fields in TARGETS:
            rows[name] = score_one(ident, url, kind, fields)
            time.sleep(0.8)
        got = sum(r["got"] for r in rows.values())
        want = sum(r["want"] for r in rows.values())
        ok = all(r["status"] == 200 for r in rows.values())
        results[ident] = {"rows": rows, "got": got, "want": want, "all200": ok}
        print(f"[{i:2d}/{total}] {ident:24} {got:3d}/{want:3d} fields  "
              f"all200={ok}  " +
              " ".join(f"{n}:{r['status']}/{r['blocks']}b" for n, r in rows.items()),
              flush=True)
        with open("bench_results.json", "w") as f:
            json.dump(results, f, indent=2)

    print("\n" + "=" * 78)
    print("RANKING (by fields recovered, then page richness)")
    print("=" * 78)
    ranked = sorted(results.items(),
                    key=lambda kv: (kv[1]["got"], kv[1]["all200"],
                                    sum(r["blocks"] for r in kv[1]["rows"].values())),
                    reverse=True)
    for ident, r in ranked:
        blocks = sum(x["blocks"] for x in r["rows"].values())
        print(f"  {ident:24} {r['got']:3d}/{r['want']:3d}  blocks={blocks:4d}  "
              f"all200={r['all200']}")


if __name__ == "__main__":
    main()
