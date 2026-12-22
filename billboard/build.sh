#!/bin/bash
# Baut „The Billboard“ (englisch, 3D-Blockstil, Tageslicht).
#   WORK=<dir> FONTS_DIR=<dir> ./build.sh
# Erwartet in $WORK: voice_raw.mp3 (ElevenLabs), huss.wav (Original-Huss), words.json (Wortzeiten nach dem Einsetzen).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-/home/user/venv/bin/python}
: "${WORK:?WORK setzen}"
cd "$WORK"
# 0) Original-Huss in die Stimme einsetzen (ersetzt die gesprochenen Huss bei 23.45 s und 65.6 s)
if [ ! -f voice.wav ]; then
  ffmpeg -y -loglevel error -i voice_raw.mp3 -ar 44100 -ac 1 v0.wav
  ffmpeg -y -loglevel error -i v0.wav -i huss.wav -filter_complex \
   "[0]atrim=0:23.45,asetpts=N/SR/TB[a];[1]aresample=44100,adelay=150,apad=whole_dur=1.55[h1];[0]atrim=25.60:65.60,asetpts=N/SR/TB[b];[1]aresample=44100,adelay=150,apad=whole_dur=1.5[h2];[0]atrim=67.60,asetpts=N/SR/TB[c];[a][h1][b][h2][c]concat=n=5:v=0:a=1[o]" \
   -map "[o]" voice.wav
fi
# 1) 3D-Frames (540x960, Cycles) – lange Laufzeit, überspringt fertige Frames
BB_TEX=$WORK/tex $PY "$HERE/render.py" "$WORK/fr" 0 2246 --res 540x960 --samples 10
# 2) Musik + SFX
$PY "$HERE/sfx.py" "$WORK"
# 3) Grading, Glow, Hochskalieren, Untertitel
$PY "$HERE/compose.py" "$WORK"
# 4) Mix (Musik duckt unter der Stimme)
ffmpeg -y -loglevel error -i music_sfx.wav -i voice.wav -filter_complex \
 "[1]aresample=44100,highpass=f=70,acompressor=threshold=0.15:ratio=3:attack=5:release=120,volume=2.0,aformat=channel_layouts=stereo[v];[v]asplit[v1][v2];[0]volume=0.5[mus];[mus][v1]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[m];[m][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[out]" \
 -map "[out]" -ar 44100 mix.wav
# 5) Encode
OUT="$HERE/billboard_story_en.mp4"
ffmpeg -y -loglevel error -i video.mp4 -c:v libx264 -b:v 5200k -preset slow -tune animation -pass 1 -an -f mp4 /dev/null
ffmpeg -y -loglevel error -i video.mp4 -i mix.wav -c:v libx264 -b:v 5200k -preset slow -tune animation -pass 2 \
 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"
ffmpeg -y -loglevel error -i "$OUT" -c:v libx264 -b:v 2700k -preset slow -tune animation -c:a aac -b:a 160k \
 -movflags +faststart "$WORK/billboard_iphone.mp4"
echo fertig "$OUT"
