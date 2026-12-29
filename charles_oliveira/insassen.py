"""Insassen für das Oliveira-Knast-Roulette: echte Alltagskleidung, leicht unterschiedliche Statur (Parodie)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "knast2d"))
import hdchar as H  # noqa: E402

NGANNOU = dict(H.NGANNOU, outfit="hoodie", cloth=(150, 40, 44), pants=(34, 34, 38), shoes=(236, 236, 236),
               height=1.08, build=1.15, eye_size=0.95, lips=1.25, brow_th=3.0)
JONES = dict(H.JONES, outfit="track", cloth=(44, 46, 58), pants=(44, 46, 58), stripe=(240, 240, 240),
             shoes=(240, 240, 240), height=1.05, build=1.02, chain=True, lips=1.15, face_w=0.96, jaw=1.05)
PEREIRA = dict(skin=(188, 134, 96), hair="slick", hair_col=(22, 18, 14), beard=None, beard_col=(24, 18, 14),
               outfit="track", cloth=(10, 120, 60), pants=(10, 120, 60), stripe=(252, 210, 40),
               shoes=(30, 30, 34), height=1.06, build=1.05, face_w=0.92, jaw=1.15, eye_size=0.9, brow_th=3.2,
               nose="wide", eye_col=(40, 28, 20))
MAKHACHEV = dict(skin=H.SKIN["light"], hair="buzz", hair_col=(30, 24, 20), beard="full", beard_col=(36, 28, 22),
                 outfit="hoodie", cloth=(120, 122, 128), pants=(40, 42, 50), shoes=(30, 30, 34), hat="beanie",
                 hat_col=(30, 30, 34), height=0.96, build=1.04, ears="cauli", face_w=1.02, eye_size=0.9,
                 eye_col=(60, 44, 30))
OLIVEIRA = dict(skin=(198, 146, 108), hair="short", hair_col=(22, 18, 14), beard="short", beard_col=(28, 20, 16),
                outfit="tee", cloth=(20, 20, 24), pants=(50, 80, 130), jeans=True, shoes=(240, 240, 240),
                print="DO BRONX", print_col=(240, 196, 50), print_size=10,
                tattoo=(40, 50, 60), chain=True, height=0.99, build=0.97, eye_col=(60, 42, 28), face_w=0.97,
                jaw=0.98, lips=1.05)

LINEUP = [("NGANNOU", NGANNOU, "27"), ("JON JONES", JONES, "28"), ("PEREIRA", PEREIRA, "29"),
          ("MAKHACHEV", MAKHACHEV, "30"), ("OLIVEIRA", OLIVEIRA, "31")]
