#!/usr/bin/env bash
# Baut „UFC Roulette – Ngannou“ (Dopamin-Loop-Skript) im alten roten 2,5D-Zellen-Stil.
#   ./build_rot.sh <work> <mix.wav>
# <work> braucht fonts/, words.json und plates/ (Blender-Platten, siehe francis_ngannou/build.sh:
#   cell spot gym (anthony_joshua), studio (islam_dulatov), riad_gold (agit_kabayel),
#   sandmine sahara sea parkhaus oct_vegas (francis_ngannou)).
# <mix.wav> ist die fertige Tonmischung aus build2d.sh (gleiche Stimme und Wortzeiten).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$1"
MIX="$2"
PY="${PY:-python}"
$PY "$HERE/compose_rot.py" "$WORK" "$WORK/frames" --jobs "${JOBS:-4}"
VF="scale=1080:1920:flags=lanczos,unsharp=5:5:0.4:5:5:0.0,format=yuv420p"
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -vf "$VF" -c:v libx264 -preset slow -b:v 6500k \
  -profile:v high -tune animation -pass 1 -passlogfile "$WORK/p2" -an -f null /dev/null
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -i "$MIX" -vf "$VF" -c:v libx264 -preset slow \
  -b:v 6500k -maxrate 9000k -bufsize 18000k -profile:v high -tune animation -pass 2 -passlogfile "$WORK/p2" \
  -c:a aac -b:a 256k -af apad -t 96.6 -movflags +faststart "$HERE/ufc_roulette_ngannou_rot.mp4"
echo "fertig: $HERE/ufc_roulette_ngannou_rot.mp4"
