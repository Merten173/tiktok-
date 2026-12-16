"""Fertige Sprachaufnahme (z. B. von elevenlabs.io) Satz für Satz in die Timeline einpassen.

  python voice_from_file.py <aufnahme.mp3> <words.json> <workdir>

words.json: Wort-Zeitstempel der Aufnahme (faster-whisper, siehe asr_words.py).
Jeder Satz wird an seinem Schlusswort erkannt, ausgeschnitten, per Time-Stretch
in seine Zeitspanne aus timeline.json gelegt -> workdir/voice.wav
"""
import json
import os
import re
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voice_elevenlabs as ve  # noqa: E402

SR = ve.SR
# Schlusswort je Satz, so wie Whisper es schreibt (normalisiert)
END = ["brooklyn", "welt", "brooklyn", "tag", "zurück", "jugendheim", "war", "bei", "damato",
       "weltmeister", "auf", "tag", "profi", "siege", "kass|cus", "mehr", "ko", "zeiten",
       "unbesiegbar", "ko", "verurteilt", "gefängnis", "holyfield", "disqualifiziert",
       "58|achtundfünfzig", "ring", "nächstes"]


def norm(w):
    return re.sub(r"[^\wäöüß]", "", w.lower())


def main():
    rec, words_path, work = sys.argv[1:4]
    tl, sents = ve.sentences_with_spans(work)
    assert len(sents) == len(END), (len(sents), len(END))
    words = json.load(open(words_path))
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", rec, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    total = tl["frames"] / ve.vo.FPS
    mix = np.zeros(int(total * SR) + SR, dtype=np.float32)
    k = 0
    start_w = 0
    for i, ((text, t0, t1), end) in enumerate(zip(sents, END)):
        keys = end.split("|")
        while not any(norm(words[k]["w"]).endswith(x) for x in keys):
            k += 1
        s, e = words[start_w]["s"], words[k]["e"]
        # Schnittpunkte in die Pausen legen
        if start_w > 0:
            s = max(s - 0.08, (words[start_w - 1]["e"] + s) / 2)
        e = min(e + 0.15, words[k + 1]["s"] - 0.02) if k + 1 < len(words) else e + 0.3
        seg = a[int(s * SR):int(e * SR)]
        idx = np.where(np.abs(seg) > 0.01)[0]
        if len(idx):
            seg = seg[max(0, idx[0] - int(0.015 * SR)): idx[-1] + int(0.05 * SR)]
        span = t1 - t0
        nxt = sents[i + 1][1] if i + 1 < len(sents) else total
        room = nxt - t0 - 0.06            # darf bis kurz vor den nächsten Satz laufen
        target = min(max(span, len(seg) / SR / 1.25), room)
        factor = (len(seg) / SR) / target
        factor = min(1.35, max(0.9, factor))
        b = ve.stretch(seg, factor)
        fade = int(0.01 * SR)
        b[:fade] *= np.linspace(0, 1, fade)
        b[-fade:] *= np.linspace(1, 0, fade)
        st = int(t0 * SR)
        n = min(len(b), len(mix) - st)
        mix[st:st + n] += b[:n]
        print(f"{i:02d} Original {len(seg)/SR:5.2f}s -> Spanne {span:5.2f}s  Tempo x{factor:.2f}  "
              f"Ende {t0 + len(b)/SR:6.2f} (nächster Satz {nxt:6.2f})  {text[:50]}")
        start_w = k + 1
        k += 1
    out = os.path.join(work, "voice.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix[:int(total * SR)], -1, 1) * 32767).astype(np.int16).tobytes())
    print("geschrieben:", out)


if __name__ == "__main__":
    main()
