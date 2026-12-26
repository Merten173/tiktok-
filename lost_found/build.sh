#!/bin/bash
# Baut „The Lost & Found“ (englisch, 3D-Blockstil).
#   WORK=<dir> FONTS_DIR=<dir> ./build.sh
# Erwartet in $WORK: words.json (Wortzeiten). Stimme: lost_found/voice.mp3
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-/home/user/venv/bin/python}
: "${WORK:?WORK setzen}"
cd "$WORK"
[ -f voice.wav ] || ffmpeg -y -loglevel error -i "$HERE/voice.mp3" -ar 44100 -ac 1 voice.wav
# 1) 3D-Frames (540x960, Cycles) – lange Laufzeit, überspringt fertige Frames
LF_TEX=$WORK/tex $PY "$HERE/render.py" "$WORK/fr" 0 2108 --res 540x960 --samples 10
# 2) Musik + SFX
$PY "$HERE/sfx.py" "$WORK"
# 3) Grading, Hochskalieren, Untertitel
$PY "$HERE/compose.py" "$WORK"
# 4) Mix
ffmpeg -y -loglevel error -i music_sfx.wav -i voice.wav -filter_complex \
 "[1]aresample=44100,highpass=f=70,acompressor=threshold=0.15:ratio=3:attack=5:release=120,volume=2.0,aformat=channel_layouts=stereo[v];[v]asplit[v1][v2];[0]volume=0.5[mus];[mus][v1]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[m];[m][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[out]" \
 -map "[out]" -ar 44100 mix.wav
# 5) Encode
OUT="$HERE/lost_found_en.mp4"
ffmpeg -y -loglevel error -i video.mp4 -c:v libx264 -b:v 5200k -preset slow -tune animation -pass 1 -an -f mp4 /dev/null
ffmpeg -y -loglevel error -i video.mp4 -i mix.wav -c:v libx264 -b:v 5200k -preset slow -tune animation -pass 2 \
 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"
ffmpeg -y -loglevel error -i "$OUT" -c:v libx264 -b:v 2700k -preset slow -tune animation -c:a aac -b:a 160k \
 -movflags +faststart "$WORK/lost_found_iphone.mp4"
echo fertig "$OUT"
