"""„UFC Roulette – Ngannou“ (Dopamin-Loop-Skript) im alten roten 2,5D-Zellen-Stil.

  python compose_rot.py <work> <outframes> [--frames t1,t2,...] [--jobs N]

Nutzt die Szenen aus francis_ngannou/compose.py (Blender-Platten) nur als Bild-Quelle: Jede alte Szene
wird über eine Zeitkarte (neue Zeit -> alte Zeit) abgespielt, ihre alten Texte sind abgeschaltet und
die Texte zum neuen Skript (Wortzeiten in <work>/words.json) kommen hier dazu. Neu: CTA in der Zelle,
Gürtel weg (FALSCH), Fury aus der Du-Sicht, Punktzettel, Kommentar-Ende. Der Roulette-Start ist
langsam und scharf (Geschwindigkeit 0 im ersten Bild), damit das erste Bild sofort lesbar ist.
"""
import importlib.util
import json
import math
import os
import random
import sys
from multiprocessing import Pool

from PIL import ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
for p in ("francis_ngannou", "conor_mcgregor", "anthony_joshua", "boxer_roulette"):
    sys.path.insert(0, os.path.join(ROOT, p))

sp_ = importlib.util.spec_from_file_location("ngold", os.path.join(ROOT, "francis_ngannou", "compose.py"))
O = importlib.util.module_from_spec(sp_)
sp_.loader.exec_module(O)
C, D, FM, M, K, fx = O.C, O.D, O.FM, O.M, O.K, O.fx
W, H, FPS = O.W, O.H, O.FPS
RED, YEL, WHITE, GOLD = O.RED, O.YEL, O.WHITE, O.GOLD
seg, ease, ease_out, lerp, clamp = O.seg, O.ease, O.ease_out, O.lerp, O.clamp
Frame, flash, blink, guard = O.Frame, O.flash, O.blink, O.guard
C_ring, fight = O.C_ring, O.fight
TOTAL = 96.6

# ------------------------------------------------------------------ Wortzeiten
T_AUS, T_GEG, T_DU, T_BRU, T_COOK, T_NAME, T_NG = 2.42, 4.14, 5.78, 6.78, 7.98, 9.52, 10.72
T_CTA, T_LIKE, T_FOLG, T_SONST, T_TEASE, T_GESP = 11.76, 12.60, 13.08, 13.72, 15.80, 17.26
T_KAM, T_SAND, T_GELD, T_PLAN, T_TRAUM, T_BOXEN = 20.76, 23.46, 24.48, 25.46, 26.64, 27.76
T_KOMMT, T_ERST = 29.00, 30.24
T_FLUCHT, T_MAR, T_SIEBEN, T_SPAN, T_ZWEI = 32.60, 33.24, 34.70, 36.10, 37.34
T_PARIS, T_STR, T_GYM = 40.02, 41.42, 42.98
T_UFC, T_HART, T_CHAMP, T_IMMER, T_FALSCH = 46.50, 49.08, 52.36, 55.14, 56.96
T_VERL, T_WARUM, T_TRAUM2 = 58.26, 61.14, 61.94
T_DRAN, T_FURY, T_UNB, T_WM, T_RIAD, T_ERSTER, T_LACH = 64.62, 66.38, 68.20, 69.28, 70.32, 73.22, 76.36
T_R3, T_HAKEN, T_BODEN, T_HALLE = 77.44, 78.28, 79.34, 80.86
T_TROTZ, T_SIEG, T_KNAPP, T_GETEILT, T_END = 82.62, 83.30, 85.68, 86.66, 88.02
T_SCHREIB, T_SCHICK = 90.06, 91.62

# ------------------------------------------------------------------ Roulette: langsamer, scharfer Start
SPIN_END = 5.0
REVEAL = T_DU
N, TARGET = O.N, O.TARGET


def roulette_pos(T):
    u = seg(T, 0.0, SPIN_END)
    # Start mit Geschwindigkeit 0 (scharfes erstes Bild), schnell in der Mitte, weich auslaufend
    g = u * u * (3 - 2 * u) if u < 0.5 else 1 - 0.5 * ((1 - u) / 0.5) ** 2.6
    return g * (N + TARGET)


for mod in (O, D):
    mod.SPIN_END, mod.REVEAL, mod.roulette_pos = SPIN_END, REVEAL, roulette_pos
O._stamp_t.clear()

# ------------------------------------------------------------------ alte Texte abschalten
_stamp, _chip, _plate, _fact, _counter, _cta_like = C.stamp, C.round_chip, C.name_plate, C.fact_box, C.counter, FM.cta_like
_big_year = M.big_year
ALLOW = set()


def _gate(fn):
    def w(img, s, *a, **k):
        if s in ALLOW:
            return fn(img, s, *a, **k)
    return w


O.stamp, O.round_chip, O.name_plate, O.fact_box = _gate(_stamp), _gate(_chip), _gate(_plate), _gate(_fact)
D.stamp = _gate(_stamp)
C.counter = _gate(_counter)
M.big_year = _gate(_big_year)
FM.cta_like = lambda *a, **k: None


def tmap(T, pts):
    """Stückweise lineare Zeitkarte neue Zeit -> alte Zeit."""
    if T <= pts[0][0]:
        return pts[0][1] + (T - pts[0][0])
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if T <= b:
            return lerp(x, y, (T - a) / (b - a))
    return pts[-1][1] + (T - pts[-1][0])


def old(fn, T, pts, allow=()):
    ALLOW.clear()
    ALLOW.update(allow)
    try:
        return fn(tmap(T, pts))
    finally:
        ALLOW.clear()


def st(img, s, T, t0, cy=620, size=64, angle=-6, col=RED, t1=None):
    if T >= t0 and (t1 is None or T < t1):
        d = ImageDraw.Draw(img)
        while size > 24 and O.text_w(d, s, O.font("mont", int(size)), 2) + 50 > W - 110:
            size -= 2
        _stamp(img, s, W / 2, cy, T - t0, size=size, angle=angle, col=col)


# ------------------------------------------------------------------ Szenen
def sc_roulette(T):
    return old(D.sc_roulette, T, [(0, 0)], allow=("AUSGEBROCHEN",))


def sc_reveal(T):
    img = old(O.sc_reveal, T, [(T_DU, T_DU), (T_COOK, 8.6), (T_NAME, 10.7), (T_NG + 0.3, 12.4), (T_CTA, 13.0)])
    st(img, "DU", T, T_DU, cy=1110, size=120, t1=T_BRU)
    st(img, "SO WAS VON COOKED", T, T_COOK, cy=1110, size=56, angle=-7, t1=T_NAME + 0.4)
    return img


def sc_cta(T):
    img = old(O.sc_teaser, T, [(T_CTA, 14.2), (T_TEASE, 17.6)])
    _cta_like(img, T - (T_LIKE - 0.5), cy=600)
    if T >= T_FOLG:
        _chip(img, "+ FOLGEN", T - T_FOLG, y=440, dur=T_TEASE - T_FOLG, col=WHITE)
    st(img, "SONST BIST DU DER NÄCHSTE", T, T_SONST + 0.3, cy=1120, size=46, angle=-5)
    return img


def sc_tease(T):
    img = old(O.sc_fury, T, [(T_TEASE, 68.6), (20.2, 73.1), (T_KAM, 73.6)], allow=("FURY AM BODEN",))
    st(img, "BLEIB BIS ZUM ENDE", T, T_TEASE + 0.1, cy=620, size=58, angle=-5, col=YEL, t1=T_GESP)
    st(img, "BOXWELT GESPALTEN", T, T_GESP + 0.6, cy=1080, size=56, angle=5, col=WHITE, t1=20.1)
    return img


def sc_mine(T):
    img = old(O.sc_mine, T, [(T_KAM, 17.74), (T_TRAUM, 23.0)])
    st(img, "KAMERUN", T, T_KAM, cy=1080, size=80, angle=-5, col=WHITE, t1=21.9)
    if 21.9 <= T < T_SAND:
        _chip(img, "MIT 10 JAHREN", T - 21.9, y=300, dur=T_SAND - 21.9, col=YEL)
    st(img, "SANDMINE", T, T_SAND, cy=1080, size=72, col=GOLD, t1=T_GELD)
    st(img, "KEIN GELD", T, T_GELD, cy=1080, size=72, angle=-5, col=WHITE, t1=T_PLAN)
    st(img, "KEIN PLAN B", T, T_PLAN, cy=1080, size=72, angle=5, t1=T_TRAUM)
    return img


def sc_traum(T):
    ax, ay, ppm = O.plate("riad_gold").anc["C2"]
    fr = Frame("riad_gold", zoom=lerp(1.75, 1.95, ease(seg(T, T_TRAUM, T_KOMMT))), center=(ax, ay - 0.45 * ppm))
    fr.add(O.NG_KID, dict(blink=blink(T), gaze=(0, -0.6), mouth="smile", brows="normal", la=(15, -20),
                          ra=(15, -20)), "C2")
    fr.flush(tint=(1.05, 1.0, 0.9))
    img = fr.img
    O.glow_spot(img, W / 2, 700, 420, (255, 210, 120), 0.25)
    img = C.gray(img, (1.08, 1.0, 0.85))
    st(img, "TRAUM: BOXEN", T, T_BOXEN, cy=620, size=72, angle=-5, col=GOLD)
    return img


def sc_erst(T):
    img = old(O.sc_jail, T, [(T_KOMMT, 30.66), (T_FLUCHT, 32.3)])
    img = C.gray(img, (1.0, 0.96, 0.92))
    if T < T_ERST:
        _chip(img, "UND JETZT KOMMT'S", T - T_KOMMT, y=440, dur=T_ERST - T_KOMMT, col=WHITE)
    st(img, "NICHT SEIN ERSTER KNAST", T, T_ERST + 0.9, cy=1080, size=50, angle=-6)
    return img


def sc_flucht(T):
    img = old(O.sc_sahara, T, [(T_FLUCHT, 24.4), (T_SIEBEN, 27.4)])
    if T >= T_MAR:
        _chip(img, "ÜBER MAROKKO", T - T_MAR, y=440, dur=33.86 - T_MAR, col=WHITE)
    st(img, "EUROPA", T, 33.86, size=84, angle=-5, col=GOLD)
    return img


def sc_sea(T):
    return old(O.sc_sea, T, [(T_SIEBEN, 27.48), (T_SIEBEN + 0.25, 28.0), (35.9, 29.6), (T_SPAN, 29.75)],
               allow=("VERSUCHE ÜBERS MEER",))


def sc_spanien(T):
    img = old(O.sc_jail, T, [(T_SPAN, 30.66), (T_ZWEI, 32.38), (T_PARIS, 33.8)], allow=("SPANIEN", "2 MONATE"))
    st(img, "EINGESPERRT", T, 38.76, cy=620, size=64, angle=-5, col=WHITE)
    return img


def sc_paris(T):
    img = old(O.sc_paris, T, [(T_PARIS, 33.66), (T_STR, 35.3), (41.9, 37.7), (T_GYM, 38.6)], allow=("PARIS",))
    st(img, "SCHLÄFT AUF DER STRASSE", T, 42.14, cy=1080, size=50, angle=-6, col=WHITE)
    return img


def sc_gym(T):
    return old(O.sc_gym, T, [(T_GYM, 39.44), (T_UFC, 41.2)], allow=("ER FINDET EIN GYM",))


def sc_ufc(T):
    img = old(O.sc_punch, T, [(T_UFC, 41.2), (49.52, 43.68), (T_CHAMP, 45.6)], allow=("SCHLAGKRAFT · EINHEITEN",))
    st(img, "UFC", T, 47.6, cy=1080, size=110, angle=-6, t1=49.4)
    st(img, "HÄRTER ALS FAST JEDER MENSCH", T, 50.3, cy=1080, size=44, angle=-5, col=WHITE)
    return img


def sc_champ(T):
    img = old(O.sc_fight, T, [(T_CHAMP, 61.7), (52.9, 62.4), (53.7, 65.56), (54.28, 67.06), (T_FALSCH, 68.5)],
              allow=("K.O.", "NEUER CHAMPION"))
    if T < T_CHAMP + 1.3:
        _big_year(img, "2021", T - T_CHAMP)
    st(img, "„DER BLEIBT FÜR IMMER“", T, T_IMMER, cy=620, size=52, angle=-5, col=WHITE)
    return img


def sc_falsch(T):
    k = ease(seg(T, T_VERL, T_WARUM))
    fr = C_ring("oct_vegas", T, T_FALSCH, T_WARUM, 1.2, 1.3)
    if T < T_VERL:
        fr.add(O.NG, dict(la=(150, 15), ra=(150, 15), props=("beltup",), mouth="teeth", blink=blink(T)), "C2")
    else:
        fr.add(O.NG_SUIT, dict(walk=T * 1.5, blink=blink(T), gaze=(1, 0), mouth="flat", brows="normal"),
               fr.anchor("C2", lerp(0.0, 1.3, k)))
    fr.flush()
    img = fr.img
    if T < T_VERL:
        O.confetti(img, T, T_FALSCH - 1.0, gold=True, n=60)
    if T_FALSCH <= T < T_FALSCH + 0.3:
        img = C.glitch(img, 1 - seg(T, T_FALSCH, T_FALSCH + 0.3))
        flash(img, 0.5 * (1 - seg(T, T_FALSCH, T_FALSCH + 0.3)), (255, 30, 30))
    st(img, "FALSCH", T, T_FALSCH, size=110, angle=-7, t1=T_VERL)
    if T >= T_VERL:
        _chip(img, "ER VERLÄSST DIE UFC", T - T_VERL, y=440, dur=T_WARUM - T_VERL, col=WHITE)
    st(img, "ALS CHAMPION", T, 60.1, cy=1080, size=66, angle=-6, col=GOLD)
    return img


def sc_traum2(T):
    fr = C_ring("riad_gold", T, T_WARUM, T_DRAN, 1.14, 1.26)
    hits = [62.3, 62.7, 63.1, 63.5, 63.9, 64.3]
    kp = C.punch_pose(guard(T), "R" if int(T * 2.5) % 2 else "L", C.punch_k(T, hits, 0.14))
    kp.update(gaze=(1, 0), mouth="teeth", brows="angry")
    fr.add(O.NG_BOX, kp, "C2")
    fr.flush(tint=(1.04, 0.98, 0.9))
    img = fr.img
    st(img, "WARUM?", T, T_WARUM, size=110, angle=-6, col=WHITE, t1=T_TRAUM2)
    st(img, "SEIN ALTER TRAUM: BOXEN", T, T_TRAUM2 + 0.6, cy=620, size=52, angle=-5, col=GOLD)
    return img


def sc_du(T):
    ax, ay, ppm = O.plate("riad_gold").anc["Rfar"]
    k = ease(seg(T, T_DRAN, T_RIAD))
    fr = Frame("riad_gold", zoom=lerp(1.5, 1.32, k), center=(ax - 40, ay - 0.7 * ppm))
    belt = T >= T_WM
    pose = dict(guard(T), gaze=(-1, 0), blink=blink(T), brows="angry", mouth="flat")
    if belt:
        kk = ease_out(seg(T, T_WM, T_WM + 0.3))
        pose.update(la=(lerp(25, 150, kk), 15), ra=(lerp(25, 150, kk), 15), props=("beltup",), mouth="grin")
    fr.add(O.FURY, pose, "Rfar")
    fr.flush()
    img = fr.img
    if T < T_DRAN + 0.1:
        flash(img, 1 - seg(T, T_DRAN, T_DRAN + 0.1))
    st(img, "JETZT BIST DU DRAN", T, T_DRAN, size=60, angle=-5, col=YEL, t1=T_FURY)
    if T >= T_FURY:
        _plate(img, "TYSON", "FURY", T - T_FURY, dur=T_UNB - T_FURY, size=74)
        _chip(img, "DAS BIST DU", T - T_FURY, y=440, dur=T_RIAD - T_FURY, col=WHITE)
    st(img, "UNBESIEGT", T, T_UNB, cy=1080, size=70, angle=-5, col=WHITE, t1=T_WM)
    st(img, "WELTMEISTER", T, T_WM, cy=1080, size=70, angle=5, col=GOLD)
    return img


def sc_riad(T):
    img = old(O.sc_fury, T, [(T_RIAD, 68.52), (T_R3, 70.9)])
    if T < T_RIAD + 1.4:
        _big_year(img, "2023", T - T_RIAD)
    if T >= T_RIAD + 1.0:
        _chip(img, "RIAD · OKTOBER 2023", T - T_RIAD - 1.0, y=440, dur=T_ERSTER - T_RIAD - 1.0, col=YEL)
    st(img, "SEIN 1. BOXKAMPF", T, 74.84, size=64, angle=-5, col=WHITE, t1=T_LACH)
    if T >= T_LACH:
        D.laugh_chips(img, T, T_LACH, T_R3)
        st(img, "ALLE LACHEN", T, T_LACH, size=72, angle=-6)
    return img


def sc_fight(T):
    img = old(O.sc_fury, T, [(T_R3, 71.0), (78.55, 73.1), (T_TROTZ, 74.4)])
    O.phone_lights(img, T, 230, 600, 200, 131, burst=1.0 if T > T_HALLE else 0.0)
    if T > T_HALLE:
        O.camera_flashes(img, T, 120, 520, 26, 59)
    if T < T_HAKEN:
        _chip(img, "RUNDE 3", T - T_R3, y=440, dur=T_HAKEN - T_R3)
    st(img, "LINKER HAKEN", T, T_HAKEN, size=80, angle=-7, t1=T_BODEN)
    st(img, "DU LIEGST AM BODEN", T, T_BODEN, cy=620, size=62, angle=-6, t1=T_HALLE)
    st(img, "DIE HALLE EXPLODIERT", T, T_HALLE + 0.2, cy=620, size=56, angle=5, col=YEL)
    return img


def scorecard(img, age, cy=640):
    if age < 0:
        return
    d = ImageDraw.Draw(img)
    rows = [("RICHTER 1", "96:93", "FURY", WHITE), ("RICHTER 2", "95:94", "FURY", WHITE),
            ("RICHTER 3", "95:94", "NGANNOU", RED)]
    bw, bh = 600, 86
    for i, (j, s, who, col) in enumerate(rows):
        k = ease_out(seg(age, i * 0.3, i * 0.3 + 0.18))
        if k <= 0:
            continue
        x0 = W / 2 - bw / 2 + (1 - k) * 300
        y0 = cy - 150 + i * (bh + 16)
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=14, fill=(14, 14, 16, 235), outline=col, width=4)
        d.text((x0 + 24, y0 + 24), j, font=O.font("mont", 26), fill=(190, 190, 195))
        d.text((x0 + 210, y0 + 6), s, font=O.font("anton", 60), fill=WHITE)
        fw = O.font("anton", 34)
        d.text((x0 + bw - 22 - d.textlength(who, font=fw), y0 + 24), who, font=fw, fill=col)


def sc_urteil(T):
    fr = C_ring("riad_gold", T, T_TROTZ, T_END, 1.1, 1.22)
    k = ease_out(seg(T, T_SIEG, T_SIEG + 0.3))
    fr.add(O.NG_BOX, dict(la=(8, -10), ra=(8, -10), mouth="frown", brows="sad", gaze=(0.5, -0.5), blink=blink(T)),
           fr.anchor("Lfar", 0.1))
    fr.add(O.FURY, dict(la=(8, -10), ra=(lerp(45, 160, k), 10), mouth="smile", gaze=(-0.5, 0)),
           fr.anchor("Rfar", -0.25))
    fr.add(C.REF, dict(la=(8, -10), ra=(lerp(45, 150, k), 0), mouth="flat"), fr.anchor("C2", 0.12), z=0)
    fr.flush(tint=(1.03, 0.98, 0.9))
    img = fr.img
    O.phone_lights(img, T, 240, 600, 160, 95)
    if T < T_KNAPP:
        _chip(img, "UND TROTZDEM …", T - T_TROTZ, y=440, dur=T_SIEG - T_TROTZ, col=WHITE)
        st(img, "SIEG FÜR DICH", T, T_SIEG + 0.6, cy=620, size=64, angle=-5, col=YEL)
    else:
        scorecard(img, T - T_KNAPP, cy=640)
    st(img, "GETEILTE ENTSCHEIDUNG", T, T_GETEILT, cy=1080, size=50, angle=-6)
    return img


def sc_end(T):
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, T_END, T_END + 2.7), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    M.title(img)
    flash(img, 0.45, (0, 0, 0))
    st(img, "HAT NGANNOU GEWONNEN?", T, T_END + 0.2, cy=560, size=56, angle=-5, t1=T_SCHREIB)
    st(img, "SCHREIB'S IN DIE KOMMENTARE", T, T_SCHREIB, cy=560, size=46, angle=-5, col=YEL)
    D.cta_end(img, T, 999, T_SCHICK)
    if T < T_END + 0.1:
        flash(img, 1 - seg(T, T_END, T_END + 0.1))
    if T > TOTAL - 0.4:
        flash(img, seg(T, TOTAL - 0.4, TOTAL), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (T_CTA, "cta", sc_cta, None),
    (T_TEASE, "tease", sc_tease, ("RIAD · 2023", "VORSCHAU")),
    (T_KAM, "mine", sc_mine, ("KAMERUN", "KINDHEIT")),
    (T_TRAUM, "traum", sc_traum, ("DER TRAUM", None)),
    (T_KOMMT, "erst", sc_erst, None),
    (T_FLUCHT, "flucht", sc_flucht, ("DIE FLUCHT", None)),
    (T_SIEBEN, "sea", sc_sea, ("MITTELMEER", None)),
    (T_SPAN, "spanien", sc_spanien, ("SPANIEN", "GEFÄNGNIS")),
    (T_PARIS, "paris", sc_paris, ("PARIS", None)),
    (T_GYM, "gym", sc_gym, ("PARIS", None)),
    (T_UFC, "ufc", sc_ufc, ("UFC", None)),
    (T_CHAMP, "champ", sc_champ, ("LAS VEGAS · 2021", "UFC 260")),
    (T_FALSCH, "falsch", sc_falsch, ("2023", None)),
    (T_WARUM, "traum2", sc_traum2, None),
    (T_DRAN, "du", sc_du, ("DU-PERSPEKTIVE", None)),
    (T_RIAD, "riad", sc_riad, ("RIAD · 28.10.2023", "BOXEN")),
    (T_R3, "fight", sc_fight, ("RIAD · 28.10.2023", "BOXEN")),
    (T_TROTZ, "urteil", sc_urteil, ("RIAD · 28.10.2023", "URTEIL")),
    (T_END, "end", sc_end, None),
]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


# ------------------------------------------------------------------ Untertitel
RED_WORDS = {"knast", "ausgebrochen", "du!", "cooked.", "francis…", "ngannou!", "like", "folg", "zelle.",
             "gespalten.", "kamerun.", "sandmine.", "boxen.", "knast.", "sieben", "spanien.", "eingesperrt.",
             "paris.", "straße.", "ufc.", "champion.", "falsch.", "warum?", "dran.", "fury.", "unbesiegt.",
             "weltmeister.", "lachen.", "haken", "boden.", "sieg.", "entscheidung.", "gewonnen?", "ngannou."}
FIX = {"Ghanu,": "NGANNOU!", "Ghanu": "Ngannou", "Ghanu.": "Ngannou.", "folgen": "folg", "Hatten": "Hat",
       "Schreibt's": "Schreib's", "schickt": "schick", "Pumptrichter": "Punktrichter", "Linke": "Linker",
       "haken": "Haken", "guckt,": "cooked.", "was,": "was", "du.": "DU!", "Francis.": "FRANCIS…"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    for w in raw:
        s = w["w"]
        if s == "wird" and 8.4 < w["s"] < 8.7:
            continue
        if s == "was" and 8.4 < w["s"] < 8.7:
            s = "von"
        if out and s.startswith("-"):
            out[-1]["w"] += s
            out[-1]["t1"] = w["e"]
            continue
        out.append({"w": s, "t0": w["s"], "t1": w["e"]})
    for o in out:
        o["w"] = FIX.get(o["w"], o["w"])
        o["red"] = o["w"].lower() in RED_WORDS
    return out


# ------------------------------------------------------------------ Kamera
GROUPS = CAM = None


def build_cam():
    cam = fx.Cam(W, H)
    prev = None
    for i in range(int(SPIN_END * FPS) + 2):
        T = i / FPS
        cell = math.floor(roulette_pos(T) + 0.5)
        if prev is not None and cell != prev and T > 3.2:
            cam.punch(T, 0.025, 0.12)
        prev = cell

    def strip_blur(img, T):
        if T >= SPIN_END:
            return img
        v = (roulette_pos(T + 1 / FPS) - roulette_pos(T)) * 290
        return fx.motion_blur(img, min(40, v * 0.25), region=(300, 960)) if v > 10 else img
    cam.dyn.append(strip_blur)
    st_ = O.stamp_time()
    if st_:
        cam.hit(st_, 0.7)
    cam.zblur(REVEAL - 0.45, REVEAL, 0.35)
    cam.hit(REVEAL, 1.3)
    cam.pulse(REVEAL, a=0.5, dur=0.6)
    for w in [w for g in GROUPS for w in g]:
        s = w["w"].lower()
        if s == "so" and 7.9 < w["t0"] < 8.1:
            cam.hit(w["t0"], 1.2)
            cam.pulse(w["t0"], a=0.5, dur=0.6)
        elif s in ("francis…", "ngannou!"):
            cam.hit(w["t0"], 1.0)
        elif w["red"] and w["t0"] > REVEAL + 0.5:
            cam.punch(w["t0"], 0.035, 0.18)
    for t0, name, fn, hd in SHOTS:
        if t0 > REVEAL + 0.1 and name != "end":
            cam.whip(t0, 70)
            cam.shake(t0, 8, 0.2)
    for t, s in ((T_LIKE, 0.6), (20.2, 1.4), (T_SAND, 0.6), (T_ERST + 0.9, 0.8), (33.86, 0.6), (37.6, 0.7),
                 (40.6, 0.8), (49.52, 2.0), (52.9, 1.8), (53.7, 1.0), (54.28, 0.9), (T_FALSCH, 1.2), (T_WARUM, 0.8),
                 (T_FURY, 0.6), (T_WM, 0.7), (T_LACH, 0.6), (78.55, 2.0), (T_BODEN, 1.0), (T_HALLE, 0.8),
                 (T_GETEILT, 0.8), (T_END + 0.2, 0.8)):
        cam.hit(t, s)
    for t in (49.52, 52.9, 78.55):
        cam.pulse(t, a=0.45, dur=0.5)
    return cam


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "UFC ROULETTE · NGANNOU", 21)
    if sub:
        C.pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        C.pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


def render_frame(args):
    try:
        _render_frame(args)
    except Exception:
        import traceback
        print("FEHLER bei", args[0] / FPS, traceback.format_exc()[-1500:], flush=True)


def _render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn, hd = shot_at(T)
    img = fn(T)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    if name in ("roulette", "reveal"):
        r = random.Random(i)
        if T > 0.8 and r.random() < 0.06:
            C.lightning(img, i, r.uniform(0.6, 1.0))
            flash(img, 0.12, (255, 60, 60))
    img = CAM.apply(img, T)
    if hd:
        header(img, *hd)
    if name == "roulette":
        C.captions(img, GROUPS, T, y=1090, size=58)
    elif name == "reveal":
        C.captions(img, GROUPS, T, y=960, size=58)
    elif name == "sea":
        C.captions(img, GROUPS, T, y=1120)
    elif name == "end":
        C.captions(img, GROUPS, T, y=1060, size=60)
    else:
        C.captions(img, GROUPS, T)
    warm = 0.6 if name in ("roulette", "reveal", "cta") else (0.3 if name in ("sea", "paris", "erst") else 1.0)
    C.grade(img, i, warm=warm).save(dst, compress_level=1)


def init(work):
    global GROUPS, CAM
    C.WORK = work
    GROUPS = C.caption_groups(load_words())
    CAM = build_cam()


def main():
    work, dst = sys.argv[1:3]
    O.make_gym(work)
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 4
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
