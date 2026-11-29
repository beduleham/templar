#!/usr/bin/env bash
# Builds the two FastPass Shorts (1080x1920, 30fps) with their soundtracks.
#   bash shorts/build.sh            -> shorts/short-a.mp4, shorts/short-b.mp4 (+ posters)
#   bash shorts/build.sh --audio-only   reuse the rendered frames, redo sound only
set -euo pipefail
cd "$(dirname "$0")"
LOUD="loudnorm=I=-14:TP=-2:LRA=11,alimiter=limit=0.84:level=false"
for x in a b; do
  if [ "${1:-}" != "--audio-only" ] || [ ! -f "short-$x.silent.mp4" ]; then
    node render.js "short-$x.html"
  fi
  python3 "sound_$x.py"
  # B carries film grain, which compresses poorly: re-encode it a little harder to stay small
  if [ "$x" = b ]; then VC=(-c:v libx264 -preset slow -crf 26 -pix_fmt yuv420p); else VC=(-c:v copy); fi
  ffmpeg -v error -y -i "short-$x.silent.mp4" -i "short-$x-audio.wav" -map 0:v -map 1:a "${VC[@]}" \
    -af "$LOUD" -ar 48000 -c:a aac -b:a 192k -movflags +faststart -shortest "short-$x.mp4"
done
ffmpeg -v error -y -ss 16.9 -i short-a.mp4 -frames:v 1 -vf scale=540:-1 -q:v 3 short-a-poster.jpg
ffmpeg -v error -y -ss 14.6 -i short-b.mp4 -frames:v 1 -vf scale=540:-1 -q:v 3 short-b-poster.jpg
echo "Built shorts/short-a.mp4 and shorts/short-b.mp4"
