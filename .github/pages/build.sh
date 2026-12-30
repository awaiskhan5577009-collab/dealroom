#!/usr/bin/env bash
# Builds every site on GitHub Pages into one folder: bash .github/pages/build.sh _site
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
mkdir -p "$1"
out=$(cd "$1" && pwd)

# site FOLDER NAME: published at /dealroom/NAME/
site() {
  (cd "$root/$1" && npm ci && npx tsc --noEmit && npx vite build --base="/dealroom/$2/" --outDir "$out/$2" --emptyOutDir)
}

site climber/ui climber
site search_app/ui search
site tools/tasks_ui tasks
site tools/xlsx_workbench_ui xlsx

# The search app has a page per address. GitHub Pages serves /search/crag from crag.html.
{ echo pipeline; echo beam; echo mcts; # old addresses, which the app redirects
  sed -nE "s#^  '/([a-z0-9-]+)': \{ link:.*#\1#p" "$root/search_app/ui/src/main.tsx"; } | while read -r page; do
  cp "$out/search/index.html" "$out/search/$page.html"
done
cp "$root/.github/pages/index.html" "$out/index.html"
