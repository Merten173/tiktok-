#!/bin/bash
# Baut „The Lighthouse must never go out“ (englisch, 3D-Blockstil).
#   WORK=<dir> FONTS_DIR=<dir> ./build.sh
# Erwartet in $WORK: voice.wav (Stimme +9 Halbtöne, Original-Huss eingesetzt), words.json (Wortzeiten).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-/home/user/venv/bin/python}
: "${WORK:?WORK setzen}"
cd "$WORK"
# 1) 3D-Frames (432x768, Cycles) – lange Laufzeit, überspringt fertige Frames
LT_WORK=$WORK $PY "$HERE/render.py" "$WORK/fr" 0 2583 --res 432x768 --samples 8
# 2) Musik + SFX
$PY "$HERE/sfx.py" "$WORK"
# 3) Hochskalieren + Untertitel
$PY "$HERE/compose.py" "$WORK"
# 4) Mix (Musik duckt unter der Stimme)
ffmpeg -y -loglevel error -i music_sfx.wav -i voice.wav -filter_complex \
 "[1]aresample=44100,highpass=f=70,acompressor=threshold=0.15:ratio=3:attack=5:release=120,volume=2.0,aformat=channel_layouts=stereo[v];[v]asplit[v1][v2];[0]volume=0.5[mus];[mus][v1]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[m];[m][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[out]" \
 -map "[out]" -ar 44100 mix.wav
# 5) Encode
OUT="$HERE/lighthouse_story_en.mp4"
ffmpeg -y -loglevel error -i video.mp4 -c:v libx264 -b:v 5200k -preset slow -tune animation -pass 1 -an -f mp4 /dev/null
ffmpeg -y -loglevel error -i video.mp4 -i mix.wav -c:v libx264 -b:v 5200k -preset slow -tune animation -pass 2 \
 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"
ffmpeg -y -loglevel error -i "$OUT" -c:v libx264 -b:v 2500k -preset slow -tune animation -c:a aac -b:a 160k \
 -movflags +faststart "$WORK/lighthouse_iphone.mp4"
echo fertig "$OUT"
