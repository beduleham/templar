#!/usr/bin/env bash
# Rebuilds the FastPass motion graphic with sound.
#   1. render.js  -> fastpass-motion.silent.mp4   (frames from fastpass-motion.html)
#   2. sound.py   -> fastpass-motion-audio.wav    (synthesized music + effects)
#   3. ffmpeg     -> fastpass-motion.mp4          (video + audio, -14 LUFS)
#                    fastpass-motion-audio.mp3    (audio for the web player)
# Pass --audio-only to skip the (slow) frame render and reuse the existing silent video.
set -euo pipefail
cd "$(dirname "$0")"
LOUD="loudnorm=I=-14:TP=-1.5:LRA=11"

if [ "${1:-}" != "--audio-only" ] || [ ! -f fastpass-motion.silent.mp4 ]; then
  node render.js
fi
python3 sound.py
ffmpeg -v error -y -i fastpass-motion.silent.mp4 -i fastpass-motion-audio.wav \
  -map 0:v -map 1:a -c:v copy -af "$LOUD" -ar 48000 -c:a aac -b:a 192k \
  -movflags +faststart -shortest fastpass-motion.mp4
ffmpeg -v error -y -i fastpass-motion-audio.wav -af "$LOUD" -ar 48000 \
  -c:a libmp3lame -b:a 192k fastpass-motion-audio.mp3
echo "Built motion/fastpass-motion.mp4 and motion/fastpass-motion-audio.mp3"

# keep the landing page's copy of the film and its poster in step
mkdir -p ../landing/media
cp fastpass-motion.mp4 ../landing/media/
ffmpeg -v error -y -ss 27.6 -i fastpass-motion.mp4 -frames:v 1 -vf scale=1600:-1 -q:v 3 ../landing/media/fastpass-motion-poster.jpg
bash ../landing/build.sh
echo "Updated landing/media and landing/index.html"
