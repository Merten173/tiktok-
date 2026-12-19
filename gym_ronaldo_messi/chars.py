"""Figuren für das Gym-Video (Karikaturen, Parodie)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "anthony_joshua"))
import puppet as P  # noqa: E402

TAN = (214, 162, 120)
RON_BASE = dict(skin=TAN, hair="quiff", hair_col=(28, 20, 16), fade=(70, 52, 40), beard=None, height=1.87,
                build=1.12, mouth="grin", brows="angry", extras=("earring",), shoes=(245, 245, 245))
# Ronaldo kommt im Shirt und zieht es aus
RON_SHIRT = P.spec(**RON_BASE, top="tshirt", top_col=(250, 250, 250), sleeve="short", bottom="shorts",
                   bottom_col=(25, 25, 28), band_col=(25, 25, 28), name="ron_shirt")
RON = P.spec(**dict(RON_BASE, extras=("earring", "abs")), top="bare", bottom="shorts", bottom_col=(25, 25, 28),
             band_col=(25, 25, 28), name="ron")
RON_SAD = dict(RON, mouth="frown", brows="sad", name="ron_sad")
MESSI = P.spec(skin=(232, 190, 150), hair="swept", hair_col=(92, 58, 34), beard="trim", beard_col=(128, 78, 44),
               top="bare", bottom="towel", bottom_col=(250, 250, 250), shoes=(250, 250, 250), height=1.70,
               build=0.98, mouth="flat", brows="normal", extras=("sleeve_L",), tattoo_col=(52, 62, 80),
               name="messi")
MONI = P.spec(skin=(240, 200, 168), hair="ponytail", hair_col=(225, 185, 80), top="tshirt", top_col=(220, 40, 70),
              sleeve="short", bottom="pants", bottom_col=(30, 30, 36), shoes=(250, 250, 250), height=1.66,
              build=0.92, mouth="flat", brows="normal", extras=("badge",), name="moni")
DU = P.spec(skin=P.SKIN["tan"], hair="short", hair_col=(40, 28, 20), top="tank", top_col=(60, 110, 200),
            bottom="shorts", bottom_col=(40, 40, 46), band_col=(40, 40, 46), shoes=(240, 240, 240),
            height=1.78, build=0.92, mouth="flat", brows="normal", name="du")
# Roulette
NEYMAR = P.spec(skin=(200, 150, 110), hair="quiff", hair_col=(230, 200, 120), fade=(60, 45, 35), beard="stubble",
                top="tshirt", top_col=(250, 220, 40), sleeve="short", bottom="shorts", bottom_col=(30, 80, 160),
                band_col=(30, 80, 160), height=1.75, build=0.92, mouth="o", name="neymar")
ZLATAN = P.spec(skin=(222, 182, 146), hair="bun", hair_col=(30, 22, 18), beard="stubble", top="tshirt",
                top_col=(30, 30, 34), sleeve="short", bottom="shorts", bottom_col=(30, 30, 34), height=1.95,
                build=1.12, mouth="grin", brows="angry", name="zlatan")
HAALAND = P.spec(skin=(246, 214, 190), hair="bun", hair_col=(235, 205, 140), top="tshirt", top_col=(120, 180, 230),
                 sleeve="short", bottom="shorts", bottom_col=(250, 250, 250), height=1.95, build=1.1, mouth="flat",
                 name="haaland")
NEUER = P.spec(skin=(244, 210, 182), hair="short", hair_col=(210, 180, 110), top="tshirt", top_col=(40, 160, 80),
               sleeve="long", bottom="shorts", bottom_col=(30, 30, 34), gloves=(240, 240, 240), glove_cuff=(30, 30, 34),
               height=1.93, build=1.08, mouth="flat", name="neuer")
KROOS = P.spec(skin=(242, 206, 176), hair="short", hair_col=(120, 84, 50), top="tshirt", top_col=(250, 250, 250),
               sleeve="short", bottom="shorts", bottom_col=(30, 30, 34), height=1.83, mouth="flat", name="kroos")
OPA = P.spec(skin=P.SKIN["pale"], hair="sides", hair_col=(200, 200, 200), beard="mustache", beard_col=(210, 210, 210),
             top="tracksuit", top_col=(120, 60, 150), top_col2=(240, 240, 240), bottom="pants",
             bottom_col=(120, 60, 150), extras=("glasses",), height=1.7, build=0.95, name="opa")
COACH = P.spec(skin=P.SKIN["brown"], hair="buzz", top="tank", top_col=(30, 30, 34), bottom="shorts",
               bottom_col=(30, 30, 34), height=1.85, build=1.3, mouth="grin", name="coach")
