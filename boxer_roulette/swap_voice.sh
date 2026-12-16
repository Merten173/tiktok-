#!/usr/bin/env bash
# Tauscht nur die Tonspur im fertigen Video gegen eine ElevenLabs-Stimme.
#   ./swap_voice.sh <voice_id> [workdir]
# Braucht: ElevenLabs-Schlüssel (Netzwerk-Secret für api.elevenlabs.io oder
# ELEVENLABS_API_KEY), python mit numpy, ffmpeg.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
VOICE_ID="$1"
WORK="${2:-$HERE/work}"
mkdir -p "$WORK"
cp "$HERE/timeline.json" "$WORK/timeline.json"
python "$HERE/voice_elevenlabs.py" build "$VOICE_ID" "$WORK"
python "$HERE/audio.py" "$WORK"
ffmpeg -v error -y -i "$WORK/music_sfx.wav" -i "$WORK/voice.wav" -filter_complex \
  "[1]aresample=44100,highpass=f=70,acompressor=threshold=0.15:ratio=3:attack=5:release=120,volume=2.2,aformat=channel_layouts=stereo[v];[v]asplit[v1][v2];[0]volume=0.5[mus];[mus][v1]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[m];[m][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[out]" \
  -map "[out]" -ar 44100 "$WORK/mix.wav"
ffmpeg -v error -y -i "$HERE/boxer_roulette_mike_tyson.mp4" -i "$WORK/mix.wav" -map 0:v -map 1:a \
  -c:v copy -c:a aac -b:a 192k -movflags +faststart -shortest "$HERE/boxer_roulette_mike_tyson_elevenlabs.mp4"
echo "fertig: $HERE/boxer_roulette_mike_tyson_elevenlabs.mp4"
