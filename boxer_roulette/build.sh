#!/usr/bin/env bash
# Baut "Boxer Roulette – Mike Tyson" komplett:
#   Stimme (Piper) -> 3D-Render (bpy/Cycles) -> Overlays (PIL) -> Ton -> MP4 (FFmpeg)
#
#   VOICE=/pfad/de_DE-thorsten-high.onnx FONTS_DIR=/pfad/fonts ./build.sh [workdir]
# FONTS_DIR muss Anton.ttf und Mont800.ttf (Montserrat ExtraBold) enthalten.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="${1:-$HERE/work}"
VOICE="${VOICE:?VOICE=Pfad zur Piper-Stimme setzen}"
export FONTS_DIR="${FONTS_DIR:-$WORK/fonts}"
mkdir -p "$WORK"

[ -f "$WORK/timeline.json" ] || python "$HERE/vo.py" "$VOICE" "$WORK"
"$HERE/render_all.sh" "$WORK" "$WORK/frames"
python "$HERE/overlay.py" "$WORK" "$WORK/frames" "$WORK/final"
python "$HERE/audio.py" "$WORK"

ffmpeg -v error -y -i "$WORK/music_sfx.wav" -i "$WORK/voice.wav" -filter_complex \
  "[1]aresample=44100,highpass=f=70,acompressor=threshold=0.15:ratio=3:attack=5:release=120,volume=2.2,aformat=channel_layouts=stereo[v];[v]asplit[v1][v2];[0]volume=0.5[mus];[mus][v1]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[m];[m][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[out]" \
  -map "[out]" -ar 44100 "$WORK/mix.wav"

ffmpeg -v error -y -framerate 30 -i "$WORK/final/f%05d.png" -i "$WORK/mix.wav" \
  -vf "vignette=PI/6,format=yuv420p" -c:v libx264 -preset slow -crf 19 \
  -c:a aac -b:a 192k -movflags +faststart -shortest "$HERE/boxer_roulette_mike_tyson.mp4"
echo "fertig: $HERE/boxer_roulette_mike_tyson.mp4"
