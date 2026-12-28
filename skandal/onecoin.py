"""Skandal-Akte: OneCoin – die Kryptoqueen aus dem Schwarzwald. Stil wie escobar.py (schnelle Schnitte,
Puls 0,5 s mit leisem Kick). Keine Gewalt.

  onecoin.py <work> --frames-dir <dir> [--jobs N] [--only t1,t2]
  onecoin.py <work> --audio
Fotos in <work>/img (siehe QUELLEN.txt): fbi (FBI-Fahndungsplakat), ruja und ruja2 (Ausschnitte daraus).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motifs_onecoin  # noqa: E402,F401  (registriert die neuen Motive)
import escobar as ES  # noqa: E402
import wirecard as WC  # noqa: E402

RJ = (0.5, 0.35)
SLIDES = [
    (0.0, "photo", dict(img="ruja.jpg", lines=["IM SCHWARZ-", "WALD"], sub="aufgewachsen", focus=RJ)),
    (2.42, "num", dict(val=4, fmt="{:.0f}", unit="MRD. $", sub="sammelt sie ein")),
    (5.00, "art", dict(art="question", akw=dict(pins=False), lines=["SPURLOS"], sub="verschwunden")),
    (8.18, "dark", dict(lines=["BIS HEUTE"])),
    (9.38, "dark", dict(lines=["IHR NAME:"])),
    (10.38, "photo", dict(img="ruja.jpg", lines=["RUJA", "IGNATOVA"], sub="", focus=RJ)),
    (12.10, "text", dict(lines=["BULGARIEN"], sub="hier wird sie geboren", ghost=True)),
    (13.72, "art", dict(art="forest", lines=["SCHRAMBERG"], sub="Schwarzwald – mit 10 Jahren")),
    (17.00, "text", dict(lines=["DOKTOR"], sub="in Konstanz")),
    (18.92, "text", dict(lines=["TOP-", "BERATERIN"], sub="bei einer der größten der Welt", ghost=True)),
    (22.76, "dark", dict(lines=["2014"])),
    (24.24, "art", dict(art="coin", lines=["ONECOIN"], sub="")),
    (25.54, "art", dict(art="coin", lines=["KRYPTO-", "WÄHRUNG"], sub="eine neue")),
    (27.30, "art", dict(art="versus", lines=["BESSER ALS", "BITCOIN"], sub="angeblich")),
    (28.84, "art", dict(art="packages", lines=["LERN-", "PAKETE"], sub="wer mitmachen will, kauft")),
    (32.48, "art", dict(art="packages", lines=["100 € BIS", "100.000 €"], sub="")),
    (35.54, "art", dict(art="coin", akw=dict(crossed=False, label="1"), lines=["DAZU COINS"], sub="")),
    (36.76, "art", dict(art="pyramid", lines=["NEUE LEUTE"], sub="anwerben")),
    (38.80, "art", dict(art="pyramid", lines=["PROVISION"], sub="für jeden neuen")),
    (40.42, "art", dict(art="stage", lines=["WIE EIN STAR"], sub="")),
    (42.76, "art", dict(art="stage", lines=["BALLKLEID"], sub="auf der Bühne")),
    (44.04, "art", dict(art="arena", lines=["WEMBLEY"], sub="London")),
    (45.92, "art", dict(art="stage", akw=dict(promise=True), lines=["IN 2 JAHREN"],
                        sub="redet niemand mehr über Bitcoin")),
    (50.26, "art", dict(art="globe", lines=["MILLIONEN"], sub="Menschen zahlen ein")),
    (51.50, "num", dict(val=170, fmt="{:.0f}", unit="LÄNDER", sub="über")),
    (54.14, "art", dict(art="piggy", lines=["ALLES", "ERSPARTE"], sub="manche zahlen")),
    (56.16, "dark", dict(lines=["DOCH ..."])),
    (57.08, "text", dict(lines=["LAUT", "ERMITTLERN"], sub="gibt es ein Problem")),
    (59.22, "art", dict(art="database", lines=["KEINE ECHTE", "BLOCKCHAIN"], sub="")),
    (61.94, "art", dict(art="database", lines=["NUR ZAHLEN"], sub="in einer Datenbank")),
    (64.58, "art", dict(art="database", akw=dict(payout=True), lines=["AUSZAHLEN?"], sub="geht nirgends")),
    (66.64, "dark", dict(lines=["OKTOBER", "2017"])),
    (67.94, "art", dict(art="board", lines=["SOFIA"], sub="sie steigt ins Flugzeug")),
    (69.98, "art", dict(art="flight_sa", lines=["NACH ATHEN"], sub="")),
    (71.90, "art", dict(art="question", lines=["NIE WIEDER"], sub="gesehen")),
    (74.48, "text", dict(lines=["IHR BRUDER"], sub="wird in Los Angeles festgenommen")),
    (76.86, "text", dict(lines=["PACKT AUS"], sub="", ghost=True)),
    (78.26, "text", dict(lines=["MIT-", "GRÜNDER"], sub="")),
    (78.96, "num", dict(val=20, fmt="{:.0f}", unit="JAHRE", sub="Gefängnis")),
    (81.34, "photo", dict(img="ruja2.jpg", lines=["UND RUJA?"], sub="", focus=(0.5, 0.35))),
    (82.48, "photo", dict(img="fbi.jpg", lines=["ANGEKLAGT"], sub="in den USA", focus=(0.5, 0.15))),
    (84.22, "photo", dict(img="fbi.jpg", lines=["FBI"], sub="Liste der Meistgesuchten", focus=(0.5, 0.75))),
    (88.16, "art", dict(art="reward", lines=["BELOHNUNG"], sub="für Hinweise")),
    (89.26, "num", dict(val=5, fmt="{:.0f}", unit="MIO. $", sub="bis zu")),
    (92.10, "photo", dict(img="ruja.jpg", lines=["KRYPTO-", "QUEEN"], sub="aus dem Schwarzwald", focus=RJ)),
    (94.76, "num", dict(val=4, fmt="{:.0f}", unit="MRD. $", sub="")),
    (96.68, "art", dict(art="question", lines=["KEINE SPUR"], sub="von ihr")),
    (98.38, "text", dict(lines=["WO IST SIE?"], sub="schreib's in die Kommentare")),
    (102.28, "text", dict(lines=["FOLG MIR"], sub="für mehr echte Skandale", heart=True)),
]
TOTAL = 105.3

WC.SLIDES = SLIDES
WC.TOTAL = TOTAL
WC.STARTS = [s[0] for s in SLIDES]
WC.DURS = [(WC.STARTS[i + 1] if i + 1 < len(WC.STARTS) else TOTAL) - WC.STARTS[i] for i in range(len(SLIDES))]
WC.NFR = int(round(TOTAL * WC.FPS))
WC.HQ = "ruja.jpg"
WC.PULSE_P = 0.5
WC.PULSE_A = 0.7
WC.BEAT_ZOOM = 0.025
ES.TOTAL = TOTAL


if __name__ == "__main__":
    if "--audio" in sys.argv:
        ES.audio(sys.argv[1])
        print("beat.wav", TOTAL)
    else:
        WC.main()
