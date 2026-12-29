#!/usr/bin/env bash
# Baut „STOPP DAS VIDEO! – Wer ist dein Gegner 2027?“ (Parodie, ohne Stimme)
#   ./build2d.sh <work>      (<work>/fonts mit Anton.ttf)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$1"
PY="${PY:-python}"
TOTAL=16.0
$PY "$HERE/compose2d.py" "$WORK" "$WORK/frames" --jobs "${JOBS:-2}"
$PY "$HERE/compose2d.py" "$WORK" --audio
ffmpeg -v error -y -i "$WORK/music_sfx.wav" -af "loudnorm=I=-14:TP=-1.5" -ar 44100 "$WORK/mix.wav"
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -i "$WORK/mix.wav" -vf format=yuv420p -c:v libx264 \
  -preset slow -crf 17 -profile:v high -tune animation -c:a aac -b:a 256k -t "$TOTAL" -movflags +faststart \
  "$HERE/stopp_gegner_2027.mp4"
echo "fertig: $HERE/stopp_gegner_2027.mp4"
