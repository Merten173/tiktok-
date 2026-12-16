"""Sprechertext -> Piper-Audio pro Phrase + Wort-Timings (timeline.json).

Syntax im Skript:
  *wort*            -> Wort im Untertitel rot hervorheben
  anzeige|gesprochen -> Untertitel zeigt 'anzeige', Piper spricht 'gesprochen'
                       (Unterstriche im gesprochenen Teil = Leerzeichen)
Aufruf: python vo.py <voice.onnx> <workdir>
"""
import json
import os
import re
import subprocess
import sys
import wave

FPS = 30
SR = 22050

# (shot_id, Mindestdauer in s, [Sätze])
SCRIPT = [
    ("roulette", 5.6, []),
    ("reveal", 0, ["Mike *Tyson.* Aus Brooklyn.",
                   "Du bist der *gefährlichste* Mann der Welt."]),
    ("street", 0, ["1978|Neunzehnhundert_achtundsiebzig, Brooklyn.",
                   "Du bist zwölf, und die großen Jungs *verprügeln* dich jeden Tag."]),
    ("fight", 0, ["Irgendwann schlägst du *zurück.*",
                  "Du klaust, prügelst dich, und landest im *Jugendheim.*"]),
    ("tryon", 0, ["Dort arbeitet ein Betreuer, der früher *Boxer* war.",
                  "Bobby Stewart bringt dir das Boxen bei."]),
    ("catskill", 0, ["Er bringt dich zu einem alten Trainer: Cus|Kass D'Amato.|Damato.",
                     "Der sagt nur: Das ist der nächste *Weltmeister.*"]),
    ("porch", 0, ["Cus|Kass nimmt dich bei sich auf.",
                  "Du trainierst jeden *Tag.*"]),
    ("debut", 0, ["1985|Neunzehnhundert_fünfundachtzig wirst du Profi.",
                  "Fünfzehn Kämpfe, fünfzehn *K.o.-Siege.*|Ka-oh-Siege."]),
    ("memorial", 0, ["Doch im November stirbt Cus.|Kass.",
                     "Deinen Titel erlebt er *nicht* mehr."]),
    ("vegas", 0, ["Ein Jahr später, Las Vegas. Zweite Runde, *K.o.*|Ka-oh.",
                  "Mit *zwanzig* bist du der jüngste Schwergewichts-Weltmeister aller Zeiten."]),
    ("tokyo", 0, ["1990|Neunzehnhundert_neunzig, Tokio. Alle halten dich für *unbesiegbar.*",
                  "Dann schlägt dich Buster Douglas *K.o.*|Ka-oh."]),
    ("prison", 0, ["1992|Neunzehnhundert_zweiundneunzig wirst du *verurteilt.*",
                   "Drei Jahre *Gefängnis.*"]),
    ("holyfield", 0, ["1997|Neunzehnhundert_siebenundneunzig, Rückkampf gegen Holyfield.",
                      "Du beißt ihm ins *Ohr.* Disqualifiziert."]),
    ("arena", 0, ["2024|Zweitausend_vierundzwanzig. Du bist *achtundfünfzig,*",
                  "und steigst noch einmal in den Ring."]),
    ("outro", 0, ["Iron Mike. Wer kommt als *Nächstes?*"]),
]

PAD_START = 0.25      # Stille vor dem ersten Satz einer Szene
GAP_PHRASE = 0.12     # Pause nach Komma
GAP_SENT = 0.32       # Pause nach Satzende
PAD_END = 0.35


def tokens(sentence):
    """-> Liste (anzeige, gesprochen, rot) je Wort"""
    out = []
    for raw in sentence.split():
        red = raw.startswith("*") or raw.rstrip(".,:!?").endswith("*")
        raw = raw.replace("*", "")
        if "|" in raw:
            disp, spoken = raw.split("|", 1)
            spoken = spoken.replace("_", "")
            # Satzzeichen der Anzeige übernehmen
            p = re.search(r"[.,:!?]+$", disp)
            if p and not re.search(r"[.,:!?]$", spoken):
                spoken += p.group(0)
        else:
            disp = spoken = raw
        out.append((disp, spoken, red))
    return out


def phrases(sentence):
    """Teilt in Phrasen an , . : ! ? (Wortgrenzen)."""
    toks, cur, res = tokens(sentence), [], []
    for t in toks:
        cur.append(t)
        if re.search(r"[.,:!?]$", t[0]):
            res.append(cur)
            cur = []
    if cur:
        res.append(cur)
    return res


def synth(voice, text, path):
    subprocess.run([sys.executable, "-m", "piper", "-m", voice, "-f", path,
                    "--length-scale", "0.95", "--sentence-silence", "0"],
                   input=text.encode(), check=True, capture_output=True)
    with wave.open(path) as w:
        data = w.readframes(w.getnframes())
        sr = w.getframerate()
    # führende/abschließende Stille kappen
    import numpy as np
    a = np.frombuffer(data, dtype=np.int16)
    thr = 300
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx):
        a = a[max(0, idx[0] - int(0.02 * sr)): idx[-1] + int(0.05 * sr)]
    return a, sr


def main():
    voice, work = sys.argv[1], sys.argv[2]
    import numpy as np
    os.makedirs(f"{work}/vo", exist_ok=True)
    timeline, audio = [], []
    t = 0.0
    k = 0
    for shot, min_dur, sentences in SCRIPT:
        start = t
        words = []
        tt = t + (PAD_START if sentences else 0)
        for s in sentences:
            ph = phrases(s)
            for j, p in enumerate(ph):
                text = " ".join(x[1] for x in p)
                k += 1
                a, sr = synth(voice, text, f"{work}/vo/p{k:03d}.wav")
                dur = len(a) / sr
                audio.append((tt, a, sr))
                weights = [max(2, len(re.sub(r"[^\wäöüß]", "", x[1]))) for x in p]
                tot = sum(weights)
                acc = tt
                for (disp, spoken, red), w in zip(p, weights):
                    d = dur * w / tot
                    words.append({"w": disp, "red": red, "t0": round(acc, 3),
                                  "t1": round(acc + d, 3)})
                    acc += d
                tt += dur
                last = j == len(ph) - 1
                tt += GAP_SENT if (last or re.search(r"[.!?:]$", p[-1][0])) else GAP_PHRASE
        end = max(tt + (PAD_END - GAP_SENT if sentences else 0), start + min_dur)
        f0 = round(start * FPS)
        f1 = round(end * FPS)
        timeline.append({"shot": shot, "f0": f0, "f1": f1, "words": words})
        t = f1 / FPS
    total = t
    mix = np.zeros(int(total * SR) + SR, dtype=np.float32)
    for st, a, sr in audio:
        assert sr == SR, sr
        i = int(st * SR)
        mix[i:i + len(a)] += a.astype(np.float32) / 32768
    with wave.open(f"{work}/voice.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix[:int(total * SR)], -1, 1) * 32767).astype(np.int16).tobytes())
    json.dump({"fps": FPS, "frames": round(total * FPS), "shots": timeline},
              open(f"{work}/timeline.json", "w"), indent=1, ensure_ascii=False)
    for s in timeline:
        print(f'{s["shot"]:10s} {s["f0"]:5d}-{s["f1"]:5d}  {(s["f1"]-s["f0"])/FPS:5.2f}s')
    print(f"Gesamt: {total:.2f}s")


if __name__ == "__main__":
    main()
