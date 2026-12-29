#!/usr/bin/env bash
# Baut das Quiz-Video „Dieser Test ist fies – schaffst du alle 10?“ (~94 s, ohne Stimme)
#   ./build.sh <work>      (<work>/fonts mit Anton.ttf und Mont800.ttf)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$1"
PY="${PY:-python}"
$PY "$HERE/compose.py" "$WORK" "$WORK/frames" --jobs "${JOBS:-3}"
$PY "$HERE/compose.py" "$WORK" --audio
ffmpeg -v error -y -i "$WORK/music_sfx.wav" -af "loudnorm=I=-14:TP=-1.5" -ar 44100 "$WORK/mix.wav"
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -i "$WORK/mix.wav" -vf format=yuv420p -c:v libx264 \
  -preset slow -crf 18 -profile:v high -tune animation -c:a aac -b:a 256k -shortest -movflags +faststart \
  "$HERE/quiz_fies_10_level.mp4"
echo "fertig: $HERE/quiz_fies_10_level.mp4"
