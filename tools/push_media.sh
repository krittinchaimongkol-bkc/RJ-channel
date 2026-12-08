#!/usr/bin/env bash
# Publish one day's upload package to the `media` branch so the owner's PC can fetch it.
# Usage: bash tools/push_media.sh 2026-12-10
# Expects uploads/<date>/ to contain the MP4s and manifest.json:
#   [{"file": "0630_slug.mp4", "title": "...", "description": "...",
#     "publish_at": "2026-12-10 06:30", "tags": ["...", "..."], "made_for_kids": false, "altered_content": false}, ...]
# The `media` branch is an orphan branch that is force-pushed each day, so MP4s never pile up in history.
set -euo pipefail
D="$1"; REPO="$(git rev-parse --show-toplevel)"; SRC="$REPO/uploads/$D"
[ -f "$SRC/manifest.json" ] || { echo "missing $SRC/manifest.json"; exit 1; }
python3 - "$SRC" <<'EOF'
import json, os, sys
d = sys.argv[1]; m = json.load(open(os.path.join(d, "manifest.json")))
for v in m:
    assert os.path.exists(os.path.join(d, v["file"])), v["file"]
    assert v["title"] and v["description"] and v["publish_at"], v
    assert len(v["title"]) <= 100, ("title too long", v["title"])
    t = v.get("tags")
    assert isinstance(t, list) and t and all(isinstance(x, str) and x for x in t), ("missing tags", v["file"])
    assert len(",".join(t)) <= 500, ("tags too long", v["file"])
print(f"manifest ok: {len(m)} videos")
EOF
TMP="$(mktemp -d)"; mkdir -p "$TMP/uploads"; cp -r "$SRC" "$TMP/uploads/"
cat > "$TMP/README.md" <<EOF
Upload package for $D. Read uploads/$D/manifest.json; times are Bangkok (GMT+7).
EOF
cd "$TMP"; git init -q; git checkout -q -b media
git add -A; git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit -q -m "Upload package $D"
git push -q -f "$(git -C "$REPO" remote get-url origin)" media
echo "pushed media branch for $D"
