#!/usr/bin/env bash
# Set the repository topics GitHub uses for search and its "Explore" pages.
#
# GitHub does NOT read the `keywords` field in pyproject.toml -- that is PyPI
# only. Topics are repository metadata and have to be set separately, which is
# what this script does.
#
#   ./tools/set_github_topics.sh                 # uses the current repo
#   ./tools/set_github_topics.sh owner/repo      # or name it explicitly
#
# Requires the GitHub CLI, authenticated:  gh auth login
set -euo pipefail

REPO="${1:-}"
if [[ -z "$REPO" ]]; then
    REPO="$(gh repo view --json nameWithOwner -q .nameWithOwner)"
fi

# GitHub allows at most 20 topics, lowercase, digits and hyphens only.
# Ordered most-searched first, so the important ones survive if the cap changes.
TOPICS=(
    facebook
    facebook-scraper
    facebook-api
    facebook-posts
    facebook-reels
    facebook-video
    facebook-profile
    scraper
    web-scraping
    data-extraction
    no-api-key
    osint
    social-media
    social-media-analytics
    engagement-metrics
    opengraph
    python
    python3
    cli
    public-data
)

echo "Setting ${#TOPICS[@]} topics on $REPO"
gh repo edit "$REPO" $(printf -- '--add-topic %s ' "${TOPICS[@]}")

echo
echo "Current topics:"
gh repo view "$REPO" --json repositoryTopics -q '.repositoryTopics[].name' | sed 's/^/  /'

cat <<'TIP'

Two more things that drive GitHub search, both set in the repo's About panel:
  * Description -- reuse the one-liner from pyproject.toml
  * Website     -- https://pypi.org/project/facebook-posts-details/
TIP
