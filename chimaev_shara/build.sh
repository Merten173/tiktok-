#!/usr/bin/env bash
# Baut „Einer beschützt dich, einer ist hinter dir her“ – Shara Bullet vs. Khamzat Chimaev (Parodie), 3D-Look.
#   ./build.sh <work>      (<work>/fonts mit Anton.ttf und Mont800.ttf; Stimme: voice.mp3 hier im Ordner)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$1"
PY="${PY:-python}"
[ -f "$WORK/words.json" ] || HF_HUB_DISABLE_XET=1 $PY "$HERE/../boxer_roulette/asr_words.py" "$HERE/voice.mp3" "$WORK/words.json"
$PY "$HERE/compose.py" "$WORK" "$WORK/frames" --jobs "${JOBS:-3}"
$PY "$HERE/compose.py" "$WORK" --audio
ffmpeg -v error -y -i "$WORK/music_sfx.wav" -i "$WORK/voice_pad.wav" -filter_complex \
  "[1]aresample=44100,highpass=f=70,acompressor=threshold=0.15:ratio=3:attack=5:release=120,volume=2.0,aformat=channel_layouts=stereo[v];[v]asplit[v1][v2];[0]volume=0.5[mus];[mus][v1]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[m];[m][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[out]" \
  -map "[out]" -ar 44100 "$WORK/mix.wav"
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -vf format=yuv420p -c:v libx264 -preset slow -b:v 6500k \
  -profile:v high -tune animation -pass 1 -passlogfile "$WORK/p2" -an -f null /dev/null
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -i "$WORK/mix.wav" -vf format=yuv420p -c:v libx264 -preset slow \
  -b:v 6500k -maxrate 10000k -bufsize 20000k -profile:v high -tune animation -pass 2 -passlogfile "$WORK/p2" \
  -c:a aac -b:a 256k -af apad -t 82.08 -movflags +faststart "$HERE/beschuetzer_shara_chimaev.mp4"
echo "fertig: $HERE/beschuetzer_shara_chimaev.mp4"
