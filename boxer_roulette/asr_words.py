"""Wort-Zeitstempel einer Sprachaufnahme mit faster-whisper (Modell 'small').

  HF_HUB_DISABLE_XET=1 python asr_words.py <aufnahme.mp3> <words.json> [sprache]

Sprache als Whisper-Code, Standard de (z. B. en für englische Videos).
"""
import json
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel

src, out = sys.argv[1:3]
lang = sys.argv[3] if len(sys.argv) > 3 else "de"
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
audio = np.frombuffer(raw, dtype=np.float32)
m = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = m.transcribe(audio, language=lang, word_timestamps=True)
words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]
json.dump(words, open(out, "w"), ensure_ascii=False, indent=0)
print(len(words), "Wörter")
