"""Ersetzt die Piper-Stimme durch ElevenLabs, ohne das Bild neu zu rendern.

Jeder Satz wird einzeln erzeugt und per Time-Stretch genau in die Zeitspanne
gelegt, die er in timeline.json hat -> Untertitel und Szenen bleiben synchron.

Schlüssel: Netzwerk-Secret für api.elevenlabs.io (Header xi-api-key) oder
Umgebungsvariable ELEVENLABS_API_KEY.

  python voice_elevenlabs.py voices                      # Stimmen auflisten
  python voice_elevenlabs.py sample <voice_id> <out.mp3> # Hörprobe
  python voice_elevenlabs.py build <voice_id> <workdir>  # -> workdir/voice.wav
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vo  # noqa: E402

API = "https://api.elevenlabs.io/v1"
MODEL = os.environ.get("ELEVEN_MODEL", "eleven_multilingual_v2")
SR = 22050


def _headers():
    h = {"Content-Type": "application/json", "Accept": "*/*"}
    key = os.environ.get("ELEVENLABS_API_KEY")
    # Ohne Variable setzt der Proxy das Netzwerk-Secret ein (Platzhalter nötig)
    h["xi-api-key"] = key or "placeholder"
    return h


def _req(url, data=None):
    body = json.dumps(data).encode() if data is not None else None
    r = urllib.request.Request(url, data=body, headers=_headers(),
                               method="POST" if data is not None else "GET")
    with urllib.request.urlopen(r, timeout=120) as resp:
        return resp.read()


def list_voices():
    data = json.loads(_req(f"{API}/voices"))
    for v in data["voices"]:
        lab = v.get("labels", {})
        print(f'{v["voice_id"]}  {v["name"]:<24} {lab.get("gender", ""):<7} '
              f'{lab.get("accent", ""):<12} {lab.get("description", "")} {lab.get("use_case", "")}')


def tts(voice_id, text, path):
    audio = _req(f"{API}/text-to-speech/{voice_id}?output_format=mp3_44100_128", {
        "text": text, "model_id": MODEL, "language_code": "de",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.35,
                           "use_speaker_boost": True},
    })
    with open(path, "wb") as f:
        f.write(audio)


def load_trimmed(path):
    """mp3 -> mono float32 @SR, Stille an Anfang/Ende gekappt"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    idx = np.where(np.abs(a) > 0.01)[0]
    return a[max(0, idx[0] - int(0.02 * SR)): idx[-1] + int(0.06 * SR)] if len(idx) else a


def stretch(a, factor):
    """Tempo ändern (factor >1 = schneller) mit ffmpeg atempo, Tonhöhe bleibt."""
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "a.wav"), os.path.join(d, "b.wav")
        with wave.open(src, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())
        chain = []
        f = factor
        while f > 2.0:
            chain.append("atempo=2.0")
            f /= 2.0
        while f < 0.5:
            chain.append("atempo=0.5")
            f /= 0.5
        chain.append(f"atempo={f:.4f}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", ",".join(chain), dst], check=True)
        with wave.open(dst) as w:
            return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def sentences_with_spans(work):
    """Sätze (gesprochener Text) mit Start/Ende aus timeline.json."""
    tl = json.load(open(os.path.join(work, "timeline.json")))
    by_shot = {s["shot"]: s for s in tl["shots"]}
    out = []
    for shot, _, sents in vo.SCRIPT:
        words = by_shot[shot]["words"]
        k = 0
        for s in sents:
            toks = vo.tokens(s)
            ws = words[k:k + len(toks)]
            k += len(toks)
            text = " ".join(t[1] for t in toks)
            for x, y in (("Kass Damato", "Cus D'Amato"), ("Kass", "Cus")):
                text = text.replace(x, y)
            out.append((text, ws[0]["t0"], ws[-1]["t1"]))
    return tl, out


def build(voice_id, work):
    tl, sents = sentences_with_spans(work)
    total = tl["frames"] / vo.FPS
    mix = np.zeros(int(total * SR) + SR, dtype=np.float32)
    cache = os.path.join(work, "eleven")
    os.makedirs(cache, exist_ok=True)
    for i, (text, t0, t1) in enumerate(sents):
        mp3 = os.path.join(cache, f"{voice_id}_{i:02d}.mp3")
        if not os.path.exists(mp3):
            tts(voice_id, text, mp3)
        a = load_trimmed(mp3)
        span = t1 - t0
        # Sprechtempo anpassen: in die Spanne einpassen, aber nicht unnatürlich
        factor = min(1.3, max(0.85, (len(a) / SR) / span))
        b = stretch(a, factor)
        st = int(t0 * SR)
        mix[st:st + len(b)] += b[:max(0, len(mix) - st)]
        print(f"{i:02d} {span:5.2f}s  Tempo x{factor:.2f}  {text}")
    out = os.path.join(work, "voice.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix[:int(total * SR)], -1, 1) * 32767).astype(np.int16).tobytes())
    print("geschrieben:", out)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "voices":
        list_voices()
    elif cmd == "sample":
        tts(sys.argv[2], "Neunzehnhundertsechsundachtzig, Las Vegas. Zweite Runde, K.o. "
            "Mit zwanzig bist du der jüngste Schwergewichts-Weltmeister aller Zeiten.", sys.argv[3])
    elif cmd == "build":
        build(sys.argv[2], sys.argv[3])
