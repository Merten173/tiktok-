#!/usr/bin/env bash
# Baut "UFC Roulette – Conor McGregor" im 2,5D-Look:
#   Wort-Zeitstempel der Stimme -> 3D-Platten (Blender) -> 2D-Komposition -> Ton -> MP4
#
#   ./build.sh <work> <stimme.mp3>
# <work>/fonts muss Anton.ttf und Mont800.ttf enthalten.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$1"
VOICE="$2"
PY="${PY:-python}"
mkdir -p "$WORK"

[ -f "$WORK/words.json" ] || HF_HUB_DISABLE_XET=1 $PY "$HERE/../boxer_roulette/asr_words.py" "$VOICE" "$WORK/words.json"
# Zelle, Boxring, Schreibtisch und Spotlight stammen aus den Joshua-Platten
$PY "$HERE/../anthony_joshua/plates.py" "$WORK/fonts" "$WORK/plates_aj" cell usyk desk spot
mkdir -p "$WORK/plates"
cp "$WORK"/plates_aj/{cell,desk,spot}* "$WORK/plates/"
cp "$WORK/plates_aj/usyk.png" "$WORK/plates/boxring.png"; cp "$WORK/plates_aj/usyk.json" "$WORK/plates/boxring.json"
$PY "$HERE/plates.py" "$WORK/fonts" "$WORK/plates"
$PY "$HERE/plates.py" "$WORK/fonts" "$WORK/plates" --anchors
$PY "$HERE/compose.py" "$WORK" "$WORK/frames" --jobs "${JOBS:-4}"
$PY "$HERE/sfx.py" "$WORK"

ffmpeg -v error -y -i "$WORK/music_sfx.wav" -i "$VOICE" -filter_complex \
  "[1]aresample=44100,highpass=f=70,acompressor=threshold=0.15:ratio=3:attack=5:release=120,volume=2.0,aformat=channel_layouts=stereo[v];[v]asplit[v1][v2];[0]volume=0.5[mus];[mus][v1]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[m];[m][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[out]" \
  -map "[out]" -ar 44100 "$WORK/mix.wav"

ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -i "$WORK/mix.wav" \
  -vf "format=yuv420p" -c:v libx264 -preset slow -crf 24 \
  -c:a aac -b:a 192k -movflags +faststart -shortest "$HERE/ufc_roulette_conor_mcgregor.mp4"
echo "fertig: $HERE/ufc_roulette_conor_mcgregor.mp4"
