#!/usr/bin/env bash
# Skandal im Handy-Look: Theranos (nachgestellt/Parodie), mit Sprecher.
#   ./build_theranos.sh <work> <stimme.mp3>
# <work>/fonts braucht Anton.ttf und Mont800.ttf. Ergebnis: theranos_stimme.mp4
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$1"
VOICE="$2"
PY="${PY:-python}"
TOTAL=95.6

[ -f "$WORK/words.json" ] || HF_HUB_DISABLE_XET=1 $PY "$HERE/../boxer_roulette/asr_words.py" "$VOICE" "$WORK/words.json"
$PY "$HERE/theranos.py" "$WORK" "$WORK/frames" --jobs "${JOBS:-2}"
$PY "$HERE/theranos.py" "$WORK" --audio
ffmpeg -v error -y -i "$WORK/beat.wav" -i "$VOICE" -filter_complex \
  "[1]aresample=44100,highpass=f=70,acompressor=threshold=0.15:ratio=3:attack=5:release=120,volume=2.0,aformat=channel_layouts=stereo[v];[v]asplit[v1][v2];[0]volume=0.6[fx];[fx][v1]sidechaincompress=threshold=0.05:ratio=3:attack=10:release=250[m];[m][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[out]" \
  -map "[out]" -ar 44100 "$WORK/mix.wav"
for pass in 1 2; do
  ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -i "$WORK/mix.wav" \
    -c:v libx264 -b:v 5000k -pass $pass -tune animation -passlogfile "$WORK/x264" -preset slow -pix_fmt yuv420p \
    $([ $pass = 1 ] && echo "-an -f mp4 /dev/null" || echo "-c:a aac -b:a 192k -af apad -t $TOTAL -movflags +faststart $HERE/theranos_stimme.mp4")
done
echo "fertig: $HERE/theranos_stimme.mp4"
