#!/usr/bin/env bash
# Baut "Dein Bodyguard für einen Tag – Duell McGregor vs. Pimblett (Parodie)" im Look „Papiertheater-3D“ (look3d/):
#   Wort-Zeitstempel der Stimme -> 3D-Szenen -> Musik/Geräusche -> Mischung mit Stimme -> MP4
#
#   ./build.sh <work> <stimme.mp3>
# <work>/fonts muss Anton.ttf und Mont800.ttf enthalten. Benötigt opencv-python-headless.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$1"
VOICE="$2"
PY="${PY:-python}"
TOTAL=93.6

[ -f "$WORK/words.json" ] || HF_HUB_DISABLE_XET=1 $PY "$HERE/../boxer_roulette/asr_words.py" "$VOICE" "$WORK/words.json"
$PY "$HERE/compose.py" "$WORK" "$WORK/frames" --jobs "${JOBS:-2}"
$PY "$HERE/compose.py" "$WORK" --audio

ffmpeg -v error -y -i "$WORK/music_sfx.wav" -i "$VOICE" -filter_complex \
  "[1]aresample=44100,highpass=f=70,acompressor=threshold=0.15:ratio=3:attack=5:release=120,volume=2.0,aformat=channel_layouts=stereo[v];[v]asplit[v1][v2];[0]volume=0.5[mus];[mus][v1]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[m];[m][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[out]" \
  -map "[out]" -ar 44100 "$WORK/mix.wav"

VF="format=yuv420p"
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -vf "$VF" -c:v libx264 -preset slow -b:v 6500k \
  -profile:v high -tune animation -pass 1 -passlogfile "$WORK/p2" -an -f null /dev/null
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -i "$WORK/mix.wav" -vf "$VF" -c:v libx264 -preset slow \
  -b:v 6500k -maxrate 10000k -bufsize 20000k -profile:v high -tune animation -pass 2 -passlogfile "$WORK/p2" \
  -c:a aac -b:a 256k -af apad -t "$TOTAL" -movflags +faststart "$HERE/ufc_roulette_ilia_topuria.mp4"
echo "fertig: $HERE/ufc_roulette_ilia_topuria.mp4"
