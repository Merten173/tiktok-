#!/usr/bin/env bash
# Rendert alle Shots nacheinander (fertige Frames werden übersprungen).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$1"; OUT="$2"; shift 2
SHOTS="${*:-roulette reveal street fight tryon catskill porch debut memorial vegas tokyo prison holyfield arena outro}"
for s in $SHOTS; do
  python "$HERE/render.py" "$s" "$WORK" "$OUT" 2>&1 | grep -E "^SHOT|Error|Traceback" || true
done
