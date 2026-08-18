# Changelog

All notable changes to this project are documented here.
This project adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-08-17

First release. Extracted from a single script into a package.

### Added
- `post_data()` for posts, reels, videos, photos and stories.
- `profile_data()` for profiles and pages.
- `get_profile_about()` / `profile_about()` for the About tabs.
- `post_data(url, with_profile=True)` attaches the author's profile under `"user"`.
- `iter_graphql_payloads()` and `parse_meta_tags()` for reaching fields the
  library does not extract itself.
- Open Graph meta tags as a second data source, filling gaps the GraphQL
  payloads leave — notably `views_count` on reels, which the payloads omit
  entirely, and an exact `profile_id_number` from `fb://profile/<id>`.
- `facebook-posts-details` command line entry point.
- 133 tests running against 14 cached page fixtures, no network required.

### Fixed
Carried over from the original script, each verified against cached fixtures:
- Photo pages (`/photo/?fbid=...`) returned no text, counts or image. They carry
  no `CometStorySections` tree; their data arrives as deferred `currMedia` chunks.
- Reel counts came from the wrong reel. A reel page preloads the next reels in
  the viewer's feed, and the `"==" in id` test used to tell them apart was just
  base64 padding. Now selected on the GraphQL payload path.
- `IndexError` from `find_parent_path_list(...)[0]` on four code paths.
- `AttributeError` when `best_description` or `profile_tile_sections` were absent.
- `get_profile_about()` returned bare `None`, but callers unpacked two values.
- `post_images` could contain an empty-string URL.
- Bare `except:` swallowed `KeyboardInterrupt`.

### Changed
- Output is normalised: `post_images` are always `{"url", "caption"}` dicts,
  counts are always `int` or `None`, `about_section` values are always lists of
  `{"value", "url"}`, and every key is always present.
- Placeholder alt-text (`"No photo description available."`) becomes `None`.
- Errors report through `logging` instead of `print`.
- Parsing is 3–4x faster on posts and profiles, and ~200x faster on large About
  pages, by replacing a backtracking regex with an anchored scan.
