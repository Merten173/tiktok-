"""Skandal-Akte: Pablo Escobar. Gleicher Stil wie ftx.py/elchapo.py, aber schnellere Schnitte (~1,5–2 s)
und schnellerer Puls (0,5 s, im Takt eines leisen Kicks).

  escobar.py <work> --frames-dir <dir> [--jobs N] [--only t1,t2]
  escobar.py <work> --audio
Fotos in <work>/img (siehe QUELLEN.txt): mugshot, karte, mural, medellin, catedral, tor, hippo, grab, ruine.
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motifs_escobar  # noqa: E402,F401  (registriert die neuen Motive)
import wirecard as WC  # noqa: E402

MUG = (0.5, 0.3)
SLIDES = [
    (0.0, "photo", dict(img="mugshot.jpg", lines=["DER GEFÄHR-", "LICHSTE MANN"], sub="", focus=MUG)),
    (1.40, "photo", dict(img="karte.jpg", lines=["KOLUMBIENS"], sub="", focus=(0.5, 0.45))),
    (2.22, "text", dict(lines=["EINER DER", "REICHSTEN"], sub="Menschen der Welt")),
    (4.12, "photo", dict(img="mural.jpg", lines=["DER WELT"], sub="", focus=(0.42, 0.55))),
    (5.46, "dark", dict(lines=["SEIN NAME:"])),
    (5.90, "photo", dict(img="mugshot.jpg", lines=["PABLO", "ESCOBAR"], sub="", focus=MUG)),
    (7.98, "photo", dict(img="mural.jpg", lines=["DER KÖNIG"], sub="des weißen Pulvers", focus=(0.42, 0.55))),
    (10.44, "photo", dict(img="medellin.jpg", lines=["MEDELLÍN"], sub="hier wächst er auf", focus=(0.5, 0.5))),
    (12.96, "text", dict(lines=["ALS", "TEENAGER"], sub="", ghost=True)),
    (14.14, "art", dict(art="tombs", lines=["GRABSTEINE"], sub="geklaut – so heißt es")),
    (15.40, "art", dict(art="tombs", akw=dict(tag=True), lines=["WEITER-", "VERKAUFT"], sub="")),
    (17.06, "dark", dict(lines=["DIE 80ER"])),
    (18.26, "photo", dict(img="medellin.jpg", lines=["MEDELLÍN-", "KARTELL"], sub="", focus=(0.25, 0.6))),
    (20.06, "text", dict(lines=["JEDEN", "MONAT"], sub="", ghost=True)),
    (21.32, "art", dict(art="smuggle", akw=dict(what="box"), lines=["TONNENWEISE"], sub="weißes Pulver in die USA")),
    (24.16, "art", dict(art="smuggle", akw=dict(what="plane"), lines=["FLUGZEUGE"], sub="")),
    (25.24, "art", dict(art="smuggle", akw=dict(what="boat"), lines=["BOOTE"], sub="")),
    (25.98, "text", dict(lines=["VERSTECKE"], sub="in allem, was man sich vorstellen kann", ghost=True)),
    (28.40, "art", dict(art="forbes", lines=["FORBES"], sub="Liste der Milliardäre")),
    (32.46, "num", dict(val=7, fmt="{:.0f}", unit="JAHRE", sub="auf der Liste")),
    (34.12, "art", dict(art="cash", lines=["BARGELD"], sub="so viel, dass es verloren geht")),
    (36.34, "text", dict(lines=["SEIN", "BRUDER"], sub="erzählt")),
    (37.60, "text", dict(lines=["MILLIARDEN"], sub="verloren – jedes Jahr", ghost=True)),
    (39.50, "art", dict(art="rats", lines=["RATTEN"], sub="fressen das Geld")),
    (41.14, "art", dict(art="cash", akw=dict(mold=True), lines=["SCHIMMEL"], sub="im Versteck")),
    (42.74, "photo", dict(img="tor.jpg", lines=["HACIENDA", "NÁPOLES"], sub="sein Anwesen", focus=(0.5, 0.35))),
    (44.80, "art", dict(art="zoo", lines=["EIGENER ZOO"], sub="")),
    (46.48, "art", dict(art="zoo", lines=["GIRAFFEN,", "ELEFANTEN"], sub="")),
    (48.32, "photo", dict(img="hippo.jpg", lines=["NILPFERDE"], sub="", focus=(0.5, 0.5))),
    (49.56, "dark", dict(lines=["SEINE", "REGEL"])),
    (50.62, "art", dict(art="plata", lines=["PLATA O", "PLOMO"], sub="")),
    (52.28, "art", dict(art="plata", akw=dict(hl="plata"), lines=["SILBER"], sub="oder Blei")),
    (53.98, "art", dict(art="plata", akw=dict(hl="plomo"), lines=["KEIN GELD?"], sub="dann eine Kugel")),
    (56.26, "text", dict(lines=["KRIEG"], sub="gegen den ganzen Staat", ghost=True)),
    (59.26, "dark", dict(lines=["1989"])),
    (60.02, "art", dict(art="planebomb", lines=["BOMBE"], sub="in einem Passagierflugzeug")),
    (63.80, "num", dict(val=110, fmt="{:.0f}", unit="MENSCHEN", sub="sterben")),
    (65.92, "dark", dict(lines=["1991"])),
    (66.66, "text", dict(lines=["ER STELLT", "SICH"], sub="")),
    (68.48, "photo", dict(img="catedral.jpg", lines=["EIGENES", "GEFÄNGNIS"], sub="", focus=(0.5, 0.4))),
    (71.30, "photo", dict(img="catedral.jpg", lines=["LA CATEDRAL"], sub="", focus=(0.3, 0.5))),
    (72.52, "art", dict(art="pitch", lines=["FUSSBALL-", "PLATZ"], sub="")),
    (73.72, "photo", dict(img="medellin.jpg", lines=["BAR + BLICK"], sub="über Medellín", focus=(0.7, 0.4))),
    (75.96, "text", dict(lines=["1 JAHR", "SPÄTER"], sub="soll er verlegt werden")),
    (78.28, "art", dict(art="wanted_e", lines=["EINFACH", "RAUS"],
                        sub="er spaziert davon")),
    (80.56, "dark", dict(lines=["AUF DER", "FLUCHT"])),
    (81.90, "text", dict(lines=["KALT"], sub="nachts", ghost=True)),
    (82.90, "text", dict(lines=["SEIN SOHN"], sub="erzählt")),
    (84.14, "art", dict(art="fire", lines=["2 MILLIONEN $"], sub="verbrannt")),
    (85.64, "art", dict(art="fire", lines=["FÜR SEINE", "TOCHTER"], sub="damit sie nicht friert")),
    (87.56, "dark", dict(lines=["2. DEZEMBER", "1993"])),
    (90.42, "art", dict(art="phone", lines=["TELEFONAT"], sub="er wird geortet")),
    (92.58, "art", dict(art="roofs", lines=["ÜBER DIE", "DÄCHER"], sub="von Medellín")),
    (94.88, "text", dict(lines=["ERSCHOSSEN"], sub="", ghost=True)),
    (96.70, "photo", dict(img="grab.jpg", lines=["1 TAG NACH"], sub="seinem 44. Geburtstag", focus=(0.5, 0.5))),
    (100.04, "photo", dict(img="ruine.jpg", lines=["ETWAS LEBT", "WEITER"], sub="", focus=(0.5, 0.5))),
    (102.62, "photo", dict(img="hippo.jpg", lines=["SEINE", "NILPFERDE"], sub="", focus=(0.35, 0.5))),
    (104.08, "num", dict(val=4, fmt="{:.0f}", unit="TIERE", sub="am Anfang")),
    (105.64, "num", dict(val=200, fmt="{:.0f}", unit="NILPFERDE", sub="heute – ungefähr")),
    (107.70, "photo", dict(img="karte.jpg", lines=["KOLUMBIEN"], sub="wird sie nicht mehr los", focus=(0.5, 0.5))),
    (109.78, "text", dict(lines=["FOLG MIR"], sub="für mehr echte Skandale", heart=True)),
]
TOTAL = 113.3

WC.SLIDES = SLIDES
WC.TOTAL = TOTAL
WC.STARTS = [s[0] for s in SLIDES]
WC.DURS = [(WC.STARTS[i + 1] if i + 1 < len(WC.STARTS) else TOTAL) - WC.STARTS[i] for i in range(len(SLIDES))]
WC.NFR = int(round(TOTAL * WC.FPS))
WC.HQ = "mugshot.jpg"
WC.PULSE_P = 0.5
WC.PULSE_A = 0.7
WC.BEAT_ZOOM = 0.025


def audio(work):
    """Effekte wie bei FTX plus ein leiser Kick auf jedem Puls (0,5 s)."""
    WC.audio(work)
    p = os.path.join(work, "beat.wav")
    with wave.open(p, "rb") as w:
        sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32) / 32767
    tt = np.arange(int(0.3 * sr)) / sr
    kick = (np.sin(2 * np.pi * (48 * tt + 70 * (1 - np.exp(-tt * 30)) / 30)) * np.exp(-tt * 12)).astype(np.float32)
    n = len(a)
    t = 0.0
    while t < TOTAL - 1.5:
        s = int(t * sr)
        e = min(n, s + len(kick))
        a[s:e] += kick[:e - s, None] * 0.16
        t += WC.PULSE_P
    a = np.tanh(a * 1.2) / np.tanh(1.2)
    with wave.open(p, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    if "--audio" in sys.argv:
        audio(sys.argv[1])
        print("beat.wav", TOTAL)
    else:
        WC.main()
