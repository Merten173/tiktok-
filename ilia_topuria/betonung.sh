#!/usr/bin/env bash
# Hebt den Namen in der Stimme hervor: "Ilia Topuria" und "El Matador" lauter, tiefe zweite Stimmspur + Hall.
#   ./betonung.sh <stimme.mp3> <ausgabe.wav>
set -euo pipefail
IN="$1"; OUT="$2"
deep() {  # $1 start, $2 ende, $3 label
  echo "[$3in]atrim=$1:$2,asetpts=PTS-STARTPTS,asetrate=37044,aresample=44100,atempo=1.1905,volume=0.8,aecho=0.8:0.55:90|190:0.45|0.28,apad=pad_dur=1.2,adelay=$(python3 -c "print(int($1*1000))")[$3]"
}
ffmpeg -v error -y -i "$IN" -filter_complex \
"[0]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=mono,asplit=3[m][s1in][s2in];\
[m]volume='if(between(t,9.45,10.55)+between(t,10.82,11.72),1.55,1)':eval=frame[main];\
$(deep 9.45 10.55 s1);$(deep 10.82 11.72 s2);\
[main][s1][s2]amix=inputs=3:normalize=0,alimiter=limit=0.95" -ar 44100 "$OUT"
