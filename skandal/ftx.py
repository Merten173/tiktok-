"""Skandal-Akte: FTX / Sam Bankman-Fried. Gleicher Stil wie elchapo.py, mit Sprecher.

  ftx.py <work> --frames-dir <dir> [--jobs N] [--only t1,t2]
  ftx.py <work> --audio
Fotos in <work>/img (siehe QUELLEN.txt): gefaengnis, portrait, shirt, headset, desk, sbf_ellison, logo, arena,
bitcoin, crash.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motifs_ftx  # noqa: E402,F401  (registriert die neuen Motive)
import wirecard as WC  # noqa: E402

ELL = (0.92, 0.3)  # Caroline Ellison (rechte Bildhälfte)
SLIDES = [
    (0.0, "photo", dict(img="gefaengnis.jpg", lines=["9 TAGE"], sub="und alles ist weg", focus=(0.5, 0.3))),
    (1.24, "num", dict(val=32, fmt="{:.0f}", unit="MILLIARDEN $", sub="so viel war seine Firma wert")),
    (5.52, "photo", dict(img="crash.jpg", lines=["ZUSAMMEN-", "BRUCH"], sub="komplett", focus=(0.5, 0.5))),
    (7.42, "photo", dict(img="portrait.jpg", lines=["DIESER", "MANN"], sub="ist dafür verantwortlich",
                         focus=(0.5, 0.3))),
    (10.36, "dark", dict(lines=["SEIN NAME:"])),
    (11.42, "photo", dict(img="shirt.png", lines=["SAM BANKMAN-", "FRIED"], sub="", focus=(0.5, 0.25))),
    (13.0, "photo", dict(img="desk.jpg", lines=["LOCKEN"], sub="kurze Hose, altes T-Shirt", focus=(0.22, 0.45))),
    (16.02, "text", dict(lines=["MIT 30"], sub="einer der reichsten Menschen der Welt", ghost=True)),
    (19.52, "art", dict(art="ftxlogo", lines=["FTX"], sub="seine Börse für Kryptogeld")),
    (23.18, "photo", dict(img="bitcoin.jpg", lines=["MILLIONEN", "KUNDEN"], sub="zahlen ihr Erspartes ein",
                          focus=(0.5, 0.45))),
    (26.1, "dark", dict(lines=["FTX IST", "ÜBERALL"])),
    (27.82, "photo", dict(img="arena.png", lines=["FTX ARENA"], sub="Basketball in Miami", focus=(0.6, 0.4))),
    (31.92, "art", dict(art="superbowl", lines=["SUPER BOWL"], sub="seine Werbung")),
    (34.32, "art", dict(art="beanbag", lines=["SITZSACK"], sub="er schläft angeblich im Büro")),
    (37.04, "art", dict(art="toyota", lines=["TOYOTA"], sub="ein ganz einfaches Auto")),
    (38.86, "text", dict(lines=["ALLES", "SPENDEN"], sub="sagt er", ghost=True)),
    (41.34, "photo", dict(img="headset.png", lines=["DER NÄCHSTE", "BUFFETT?"], sub="sagen die Medien",
                          focus=(0.5, 0.35))),
    (44.22, "dark", dict(lines=["HINTER DEN", "KULISSEN"])),
    (47.42, "art", dict(art="twofirms", lines=["ALAMEDA", "RESEARCH"], sub="die zweite Firma")),
    (49.0, "photo", dict(img="sbf_ellison.jpg", lines=["CAROLINE", "ELLISON"], sub="seine Ex-Freundin führt Alameda",
                         focus=ELL)),
    (52.06, "art", dict(art="twofirms", akw=dict(flow=True), lines=["HEIMLICH"], sub="Alameda nimmt das Geld der Kunden")),
    (56.0, "text", dict(lines=["MILLIARDEN"], ghost=True)),
    (57.04, "art", dict(art="spend", lines=["WETTEN, VILLEN,", "POLITIKER"], sub="Häuser auf den Bahamas, Spenden")),
    (61.64, "dark", dict(lines=["2. NOVEMBER", "2022"])),
    (63.36, "art", dict(art="news", lines=["ALLES", "KOMMT RAUS"], sub="")),
    (65.62, "art", dict(art="bankrun", lines=["ALLE WOLLEN", "IHR GELD"], sub="zurück")),
    (67.42, "num", dict(val=6, fmt="{:.0f}", unit="MILLIARDEN $", sub="abgehoben in 3 Tagen")),
    (69.74, "art", dict(art="vault", lines=["NICHT MEHR", "DA"], sub="das Geld der Kunden")),
    (72.34, "photo", dict(img="crash.jpg", lines=["PLEITE"], sub="11. November 2022", focus=(0.75, 0.5))),
    (75.24, "text", dict(lines=["9 TAGE"], sub="nach dem ersten Bericht", ghost=True)),
    (77.54, "art", dict(art="cuffs", lines=["BAHAMAS"], sub="Festnahme im Dezember 2022")),
    (80.72, "art", dict(art="flight_bs", lines=["AUSGELIEFERT"], sub="an die USA")),
    (82.86, "photo", dict(img="sbf_ellison.jpg", lines=["SIE SAGT", "GEGEN IHN AUS"], sub="Caroline Ellison vor Gericht",
                          focus=ELL)),
    (85.8, "art", dict(art="jury", lines=["WENIGE", "STUNDEN"], sub="brauchen die Geschworenen")),
    (88.24, "text", dict(lines=["SCHULDIG"], sub="in allen 7 Punkten", ghost=True)),
    (90.56, "art", dict(art="gavel", lines=["25 JAHRE"], sub="Gefängnis")),
    (93.76, "photo", dict(img="gefaengnis.jpg", lines=["VERURTEILT"], sub="vom Milliardär zum Betrüger",
                          focus=(0.5, 0.3))),
    (97.5, "text", dict(lines=["JAHRELANG"], sub="warten Millionen Kunden auf ihr Geld", ghost=True)),
    (101.0, "text", dict(lines=["FOLG MIR"], sub="für mehr echte Skandale", heart=True)),
]
TOTAL = 103.9

WC.SLIDES = SLIDES
WC.TOTAL = TOTAL
WC.STARTS = [s[0] for s in SLIDES]
WC.DURS = [(WC.STARTS[i + 1] if i + 1 < len(WC.STARTS) else TOTAL) - WC.STARTS[i] for i in range(len(SLIDES))]
WC.NFR = int(round(TOTAL * WC.FPS))
WC.HQ = "gefaengnis.jpg"

if __name__ == "__main__":
    WC.main()
