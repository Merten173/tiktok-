#!/usr/bin/env bash
# Baut das Testvideo komplett: Stimme (Piper) -> 3D-Render (bpy/Cycles) -> Ton -> MP4 (FFmpeg)
# Voraussetzungen: python mit bpy + piper-tts, ffmpeg, Piper-Stimme de-thorsten-low.onnx
#   VOICE=/pfad/de-thorsten-low.onnx ./build.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="${WORK:-$HERE/work}"
VOICE="${VOICE:?Pfad zur Piper-Stimme (de-thorsten-low.onnx) in VOICE setzen}"
mkdir -p "$WORK/frames" "$WORK/vo"

i=0
while IFS= read -r line; do
  i=$((i+1))
  echo "$line" | python -m piper -m "$VOICE" -f "$WORK/vo/s$i.wav" --length-scale 0.92
done <<'EOF'
Geschichts-Roulette! Wer ist heute dran?
Mike Tyson!
Neunzehnhundertsechsundachtzig, mit nur zwanzig Jahren: der jüngste Schwergewichts-Weltmeister aller Zeiten.
EOF

python "$HERE/scene.py" "$WORK/frames" 1 300
python "$HERE/sfx.py" "$WORK/frames_ticks.txt" "$WORK/sfx.wav"

ffmpeg -v error -y -i "$WORK/sfx.wav" -i "$WORK/vo/s1.wav" -i "$WORK/vo/s2.wav" -i "$WORK/vo/s3.wav" \
  -filter_complex "[1]aresample=44100,adelay=200,volume=1.6[a];[2]aresample=44100,adelay=3450,volume=1.8[b];[3]aresample=44100,adelay=4300,volume=1.6[c];[a][b][c]amix=inputs=3:normalize=0,highpass=f=80,acompressor=threshold=0.2:ratio=3[v];[0]volume=0.55[s];[s][v]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5,atrim=0:10,aformat=channel_layouts=stereo[out]" \
  -map "[out]" -ar 44100 "$WORK/mix.wav"

# Weißer Blitz am Schnitt (Frame 121 = 4.0 s), leichte Vignette
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%04d.png" -i "$WORK/mix.wav" \
  -vf "eq=brightness='if(between(t,3.93,4.2),0.5*(1-abs(t-4.0)/0.2),0)':eval=frame,vignette=PI/5,format=yuv420p" \
  -c:v libx264 -preset slow -crf 18 -c:a aac -b:a 192k -movflags +faststart -shortest \
  "$HERE/mike_tyson_geschichts_roulette.mp4"
echo "fertig: $HERE/mike_tyson_geschichts_roulette.mp4"
