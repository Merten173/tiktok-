#!/usr/bin/env bash
# Baut das Look-Beispiel (2D-Figuren im 3D-Papiertheater, ohne Sprecher) direkt in 1080x1920.
#   ./build.sh <arbeitsordner>   (braucht numpy, Pillow und opencv-python-headless; Ordner mit fonts/)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$1"
PY="${PY:-python3}"
"$PY" "$HERE/demo.py" "$WORK" "$WORK/frames" --jobs "${JOBS:-4}"
"$PY" "$HERE/demo.py" "$WORK" --audio
cd "$WORK"
ffmpeg -v error -y -framerate 30 -i frames/f%05d.png -c:v libx264 -preset slow -b:v 9000k -maxrate 12000k \
  -bufsize 18000k -pix_fmt yuv420p -pass 1 -passlogfile lk -an -f null /dev/null
ffmpeg -v error -y -framerate 30 -i frames/f%05d.png -i demo_audio.wav -c:v libx264 -preset slow -b:v 9000k \
  -maxrate 12000k -bufsize 18000k -pix_fmt yuv420p -pass 2 -passlogfile lk -c:a aac -b:a 192k -shortest \
  -movflags +faststart "$WORK/roh.mp4"
ffmpeg -v error -y -i "$WORK/roh.mp4" -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 192k \
  -movflags +faststart "$HERE/look_beispiel_3d.mp4"
echo "fertig: $HERE/look_beispiel_3d.mp4"
