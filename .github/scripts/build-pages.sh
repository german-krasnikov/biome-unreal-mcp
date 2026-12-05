#!/usr/bin/env bash
set -euo pipefail

site_dir="${1:-site}"
mkdocs build --strict --site-dir "$site_dir"

gallery=https://german-krasnikov.github.io/biome-html/unreal/
mkdir -p "$site_dir/html"

write_redirect() {
  local destination="$1"
  local output="$2"
  cat > "$output" <<EOF
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Playable demo moved</title>
<link rel="canonical" href="$destination">
<meta http-equiv="refresh" content="0;url=$destination">
<a href="$destination">Continue to the playable demo</a>
</html>
EOF
}

write_redirect "$gallery" "$site_dir/html/index.html"
write_redirect "${gallery}unreal.html" "$site_dir/html/unreal.html"
