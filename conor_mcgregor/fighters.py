"""Figuren für das McGregor-Video (nutzt puppet.py aus anthony_joshua)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "anthony_joshua"))
import puppet as P  # noqa: E402

GREEN = (30, 140, 70)
BLACK = (24, 24, 28)


def mma(**kw):
    """Basis für UFC-Kämpfer: lange Kampfshorts, offene MMA-Handschuhe, barfuß."""
    base = dict(top="bare", bottom="fightshorts", gloves=BLACK, glove_kind="mma", glove_cuff=BLACK,
                shoes=None, mouth="flat")
    base.update(kw)
    s = P.spec(**base)
    s["shoes"] = s["skin"]
    return s


MC_BASE = dict(skin=P.SKIN["pale"], hair="short", hair_col=(92, 56, 32), beard="full", beard_col=(150, 82, 40),
               height=1.75, build=1.0, mouth="grin", brows="angry", name="mc")

MC = {
    "mma": mma(**MC_BASE, bottom_col=BLACK, band_col=GREEN, extras=("tattoo",)),
    "boxing": P.spec(**dict(MC_BASE, top="bare", bottom="trunks", bottom_col=(245, 245, 245), band_col=GREEN,
                            gloves=(245, 245, 245), glove_cuff=GREEN, boots=BLACK, shoes=BLACK, extras=("tattoo",))),
    "suit": P.spec(**dict(MC_BASE, top="jacket", top_col=(70, 80, 100), sleeve="long", bottom="pants",
                          bottom_col=(70, 80, 100), shoes=(90, 55, 30))),
    "track": P.spec(**dict(MC_BASE, beard="stubble", top="tracksuit", top_col=(40, 110, 60), top_col2=(240, 240, 240),
                           bottom="pants", bottom_col=(40, 110, 60), shoes=(240, 240, 240), mouth="flat",
                           brows="normal")),
    "street": P.spec(**dict(MC_BASE, top="hoodie", top_col=(30, 30, 34), bottom="pants", bottom_col=(40, 45, 60),
                            shoes=(240, 240, 240))),
}
MC_RED = P.spec(**dict(MC_BASE, top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158), bottom="pants",
                       bottom_col=(105, 107, 112), shoes=(30, 30, 32), eyes="red"))

ALDO = mma(skin=P.SKIN["tan"], hair="buzz", hair_col=(25, 20, 16), bottom_col=(250, 210, 30), band_col=(30, 140, 60),
           height=1.70, build=1.0, brows="angry", name="aldo")
ALDO_TRACK = P.spec(skin=P.SKIN["tan"], hair="buzz", hair_col=(25, 20, 16), top="tracksuit", top_col=(250, 210, 30),
                    top_col2=(30, 140, 60), bottom="pants", bottom_col=(30, 140, 60), shoes=(240, 240, 240),
                    height=1.70, brows="angry", mouth="flat", name="aldo")
DIAZ = mma(skin=P.SKIN["light"], hair="short", hair_col=(70, 50, 35), beard="stubble", bottom_col=(245, 245, 245),
           band_col=BLACK, height=1.83, build=0.95, brows="angry", name="diaz")
KHABIB = mma(skin=P.SKIN["light"], hair="buzz", hair_col=(25, 20, 16), beard="full", beard_col=(30, 24, 20),
             bottom_col=BLACK, band_col=(200, 30, 30), height=1.78, build=1.12, brows="angry", name="khabib")
POIRIER = mma(skin=P.SKIN["light"], hair="short", hair_col=(35, 28, 22), beard="stubble", bottom_col=(200, 30, 35),
              band_col=(245, 245, 245), height=1.75, build=1.02, name="poirier")
HOLLOWAY = mma(skin=P.SKIN["tan"], hair="short", hair_col=(22, 18, 15), beard="stubble", bottom_col=(245, 245, 245),
               band_col=(30, 80, 190), height=1.80, build=0.98, mouth="smile", name="holloway")
MAY = P.spec(skin=(110, 70, 45), hair="buzz", hair_col=(15, 12, 10), bottom_col=BLACK, band_col=(236, 180, 40),
             gloves=BLACK, glove_cuff=(236, 180, 40), boots=BLACK, shoes=BLACK, height=1.73, build=0.95,
             mouth="smile", name="may")
REF_UFC = P.spec(skin=P.SKIN["light"], hair="short", hair_col=(120, 120, 125), top="shirt", top_col=(30, 30, 34),
                 sleeve="short", bottom="pants", bottom_col=(30, 30, 34), height=1.82, mouth="flat", name="ref")


def roulette_fighters():
    rows = [
        ("KHABIB", "light", "buzz", "full", 1.78, 1.12),
        ("JONES", "brown", "buzz", None, 1.93, 1.15),
        ("ADESANYA", "dark", "short", None, 1.93, 0.95),
        ("PEREIRA", "tan", "buzz", None, 1.93, 1.0),
        ("TOPURIA", "light", "short", "stubble", 1.70, 1.05),
        ("POIRIER", "light", "short", "stubble", 1.75, 1.02),
        ("DIAZ", "light", "short", "stubble", 1.83, 0.95),
        ("ALDO", "tan", "buzz", None, 1.70, 1.0),
        ("HOLLOWAY", "tan", "short", "stubble", 1.80, 0.98),
        ("OLIVEIRA", "tan", "short", "stubble", 1.78, 1.0),
        ("CHIMAEV", "light", "buzz", "full", 1.88, 1.15),
        ("GAETHJE", "light", "short", None, 1.80, 1.08),
        ("VOLKANOVSKI", "light", "buzz", None, 1.68, 1.08),
        ("NGANNOU", "dark", "buzz", None, 1.93, 1.3),
    ]
    pal = [(200, 30, 30), (30, 70, 200), (245, 245, 245), (20, 20, 22), (230, 180, 30), (30, 130, 60)]
    out = []
    for i, (n, sk, hs, bd, h, b) in enumerate(rows):
        c = pal[i % len(pal)]
        out.append((n, mma(skin=P.SKIN[sk], hair=hs, hair_col=(25, 20, 16), beard=bd, beard_col=(30, 24, 20),
                           bottom_col=c, band_col=(240, 240, 240) if c != (245, 245, 245) else BLACK, height=h,
                           build=b, brows="angry", name=n)))
    return out
