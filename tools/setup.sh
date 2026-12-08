#!/usr/bin/env bash
# One-time setup per fresh container: Thai web fonts + background music beds.
set -e
T="$(cd "$(dirname "$0")" && pwd)"
if [ ! -f "$T/fonts/kanit-thai-700-normal.woff2" ]; then
  tmp=$(mktemp -d); (cd "$tmp" && npm init -y >/dev/null && npm i --silent @fontsource/kanit @fontsource/sarabun >/dev/null)
  mkdir -p "$T/fonts"
  cp "$tmp"/node_modules/@fontsource/kanit/files/kanit-{thai,latin}-{500,700}-normal.woff2 \
     "$tmp"/node_modules/@fontsource/sarabun/files/sarabun-{thai,latin}-{500,700}-normal.woff2 "$T/fonts/"
fi
mkdir -p "$T/music"
gen() { # name prompt
  [ -s "$T/music/$1.mp3" ] && return
  python3 -c 'import json,sys;print(json.dumps({"prompt":sys.argv[1],"music_length_ms":95000,"force_instrumental":True}))' "$2" > /tmp/music_req.json
  curl -sf -o "$T/music/$1.mp3" -X POST "https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128" \
    -H "xi-api-key: dummy" -H "Content-Type: application/json" -d @/tmp/music_req.json
}
gen pride  "Instrumental cinematic Thai traditional background score: ranat ek xylophone and khim dulcimer melody over warm strings and soft taiko-like drums, proud, uplifting, emotional, building gently, steady tempo 90 bpm, no vocals, suitable under narration"
gen solemn "Instrumental solemn, reverent and tender background music: slow solo piano with soft sustained strings and a gentle Thai khim, mournful but warm and dignified, very calm, slow tempo 60 bpm, no drums, no vocals, suitable under narration"
echo "setup ok"
