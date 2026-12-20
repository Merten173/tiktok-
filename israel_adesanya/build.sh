#!/usr/bin/env bash
# Baut "UFC Roulette – Israel Adesanya" im 2,5D-Look mit viralen Kamera-Effekten (fx.py):
#   Wort-Zeitstempel der Stimme -> 3D-Platten (Blender) -> 2D-Komposition -> Ton -> MP4
#
#   ./build.sh <work> <stimme.mp3>
# <work>/fonts muss Anton.ttf und Mont800.ttf enthalten.
# Ausgabe 1080x1920 (Lanczos + leichtes Schärfen), 2-Pass 5,2 Mbit/s (unter 100 MB für GitHub).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$1"
VOICE="$2"
PY="${PY:-python}"
mkdir -p "$WORK/plates"

[ -f "$WORK/words.json" ] || HF_HUB_DISABLE_XET=1 $PY "$HERE/../boxer_roulette/asr_words.py" "$VOICE" "$WORK/words.json"
# Zelle + Spotlight (Joshua), Fotostudio (Dulatov), Ringe (Kabayel), Oktagons Riad (Ngannou) / New York (Makhachev)
$PY "$HERE/../anthony_joshua/plates.py" "$WORK/fonts" "$WORK/plates_aj" cell spot
cp "$WORK"/plates_aj/{cell,spot}* "$WORK/plates/"
$PY "$HERE/../islam_dulatov/plates.py" "$WORK/fonts" "$WORK/plates" studio
$PY "$HERE/../agit_kabayel/plates.py" "$WORK/fonts" "$WORK/plates" monaco wbc
$PY "$HERE/../francis_ngannou/plates.py" "$WORK/fonts" "$WORK/plates" oct_riad
$PY "$HERE/../islam_makhachev/plates.py" "$WORK/fonts" "$WORK/plates" oct_msg
# Neue Platten: Lagos, Schule in Rotorua, Oktagons Melbourne / Miami
$PY "$HERE/plates.py" "$WORK/fonts" "$WORK/plates"
$PY "$HERE/compose.py" "$WORK" "$WORK/frames" --jobs "${JOBS:-4}"
$PY "$HERE/sfx.py" "$WORK"

ffmpeg -v error -y -i "$WORK/music_sfx.wav" -i "$VOICE" -filter_complex \
  "[1]aresample=44100,highpass=f=70,acompressor=threshold=0.15:ratio=3:attack=5:release=120,volume=2.0,aformat=channel_layouts=stereo[v];[v]asplit[v1][v2];[0]volume=0.5[mus];[mus][v1]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[m];[m][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[out]" \
  -map "[out]" -ar 44100 "$WORK/mix.wav"

VF="scale=1080:1920:flags=lanczos,unsharp=5:5:0.4:5:5:0.0,format=yuv420p"
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -vf "$VF" -c:v libx264 -preset slow -b:v 5200k \
  -profile:v high -tune animation -pass 1 -passlogfile "$WORK/p2" -an -f null /dev/null
ffmpeg -v error -y -framerate 30 -i "$WORK/frames/f%05d.png" -i "$WORK/mix.wav" -vf "$VF" -c:v libx264 -preset slow \
  -b:v 5200k -maxrate 8000k -bufsize 16000k -profile:v high -tune animation -pass 2 -passlogfile "$WORK/p2" \
  -c:a aac -b:a 256k -af apad -t 86.0 -movflags +faststart "$HERE/ufc_roulette_israel_adesanya.mp4"
echo "fertig: $HERE/ufc_roulette_israel_adesanya.mp4"
