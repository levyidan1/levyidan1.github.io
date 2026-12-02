#!/usr/bin/env bash
# Publish the static site to the gh-pages branch, which GitHub Pages serves.
# The custom domain is written into CNAME so a force-push does not clear it.

set -euo pipefail

if [[ -z "${GITHUB_TOKEN:-}" || -z "${GITHUB_REPOSITORY:-}" ]]; then
  echo "GITHUB_TOKEN and GITHUB_REPOSITORY are required." >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAGE="$(mktemp -d)"
cleanup() { rm -rf "$STAGE"; }
trap cleanup EXIT

cd "$ROOT"
python3 scripts/check_site.py

copy_path() {
  local path="$1"
  mkdir -p "$STAGE/$(dirname "$path")"
  cp -a "$ROOT/$path" "$STAGE/$path"
}

for path in \
  index.html \
  404.html \
  research.html \
  robots.txt \
  sitemap.xml \
  CNAME \
  .nojekyll \
  favicon.svg \
  favicon-32x32.png \
  favicon-16x16.png \
  apple-touch-icon.png \
  css \
  js \
  img \
  fonts \
  projects \
  teaching
do
  copy_path "$path"
done

test "$(tr -d '[:space:]' < "$STAGE/CNAME")" = "idanlevy.com"
test -f "$STAGE/index.html"
test -f "$STAGE/.nojekyll"

cd "$STAGE"
git init -b gh-pages
git add -A
git -c user.name="github-actions[bot]" \
  -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit -m "Publish site to GitHub Pages"
# The token is passed in the remote URL and must not be printed.
git push --force "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" HEAD:gh-pages >/dev/null
echo "Published to gh-pages."
