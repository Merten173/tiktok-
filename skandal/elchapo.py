"""Skandal-Akte: El Chapo. Gleicher Stil wie wirecard.py (Folien, Fotos, gezeichnete Motive), mit Sprecher.

  elchapo.py <work> --frames-dir <dir> [--jobs N] [--only t1,t2]
  elchapo.py <work> --audio
Fotos in <work>/img (vom Nutzer geliefert): mugshot, auslieferung, gefaengnis_ny, tunnel, karte, dollar, flagge.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motifs_chapo  # noqa: E402,F401  (registriert die neuen Motive)
import wirecard as WC  # noqa: E402

SLIDES = [
    (0.0, "photo", dict(img="mugshot.jpg", lines=["ENTKOMMEN"], sub="aus Mexikos sicherstem Gefängnis",
                        focus=(0.5, 0.35))),
    (3.1, "art", dict(art="cctv", akw=dict(gone=True), lines=["KAMERAS", "ÜBERALL"], sub="in jeder Zelle")),
    (4.7, "dark", dict(lines=["VER-", "SCHWUNDEN"])),
    (7.3, "photo", dict(img="tunnel.jpg", lines=["DURCH DIE", "DUSCHE"], sub="", focus=(0.5, 0.5))),
    (9.4, "photo", dict(img="auslieferung.jpg", lines=["JOAQUÍN", "GUZMÁN"], sub="", focus=(0.47, 0.35))),
    (12.6, "photo", dict(img="mugshot.jpg", lines=["EL CHAPO"], sub="„der Kleine“", focus=(0.5, 0.45))),
    (15.7, "num", dict(val=12.6, fmt="{:.1f}", unit="MILLIARDEN", sub="US-Dollar verlangt ein US-Gericht", dec=True)),
    (20.2, "photo", dict(img="karte.jpg", lines=["SINALOA"], sub="Mexiko – ein armes Bergdorf", focus=(0.29, 0.42))),
    (23.28, "art", dict(art="oranges", lines=["ORANGEN"], sub="verkauft er als Kind")),
    (24.78, "photo", dict(img="flagge.jpg", lines=["SINALOA-", "KARTELL"], sub="eines der mächtigsten der Welt",
                          focus=(0.5, 0.45))),
    (30.36, "dark", dict(lines=["SEIN TRICK:", "TUNNEL"])),
    (32.14, "art", dict(art="border", lines=["UNTER DER", "GRENZE"], sub="mit Licht, Lüftung und Schienen")),
    (37.46, "text", dict(lines=["TONNEN", "KOKAIN"], sub="unbemerkt in die USA", ghost=True)),
    (40.92, "photo", dict(img="dollar.jpg", lines=["SO VIEL", "GELD"], sub="", focus=(0.42, 0.5))),
    (42.52, "art", dict(art="richlist", lines=["FORBES"], sub="setzt ihn auf die Milliardärsliste")),
    (46.2, "art", dict(art="cuffs", lines=["1993"], sub="festgenommen")),
    (48.42, "dark", dict(lines=["2001:", "WIEDER WEG"])),
    (50.92, "art", dict(art="cart", lines=["WÄSCHEWAGEN"], sub="laut Berichten")),
    (53.48, "art", dict(art="wanted2", lines=["13 JAHRE"], sub="auf der Flucht")),
    (57.62, "art", dict(art="cuffs", lines=["2014"], sub="endlich gefasst")),
    (60.48, "dark", dict(lines=["11. JULI", "2015"])),
    (63.44, "art", dict(art="cctv", lines=["ÜBERWACHUNG"], sub="Gefängnis Altiplano, Zelle 20")),
    (66.28, "art", dict(art="cctv", akw=dict(gone=True), lines=["KOMMT NICHT", "ZURÜCK"], sub="")),
    (68.64, "photo", dict(img="tunnel.jpg", lines=["DER TUNNEL"], sub="direkt unter der Dusche", focus=(0.5, 0.5))),
    (70.66, "art", dict(art="escape", lines=["1,5 KM"], sub="Luftschacht, Licht, Motorrad auf Schienen")),
    (76.0, "text", dict(lines=["6 MONATE", "SPÄTER"], sub="wieder gefasst")),
    (78.48, "art", dict(art="interview", lines=["SEAN PENN"], sub="das heimliche Interview")),
    (82.78, "text", dict(lines=["KEIN", "RISIKO"], sub="mehr für Mexiko")),
    (85.82, "art", dict(art="flight", lines=["AUSGELIEFERT"], sub="an die USA – Januar 2017")),
    (88.4, "photo", dict(img="gefaengnis_ny.jpg", lines=["NEW YORK"], sub="der Prozess", focus=(0.45, 0.45))),
    (91.0, "text", dict(lines=["SCHULDIG"], sub="in allen 10 Anklagepunkten", ghost=True)),
    (92.8, "art", dict(art="gavel", lines=["LEBENSLANG"], sub="plus 30 Jahre")),
    (95.92, "art", dict(art="bars", lines=["SUPERMAX"], sub="das sicherste Gefängnis der USA")),
    (99.04, "art", dict(art="hours", lines=["23 STUNDEN"], sub="am Tag allein in der Betonzelle")),
    (102.78, "dark", dict(lines=["KEIN", "TUNNEL."])),
    (105.2, "text", dict(lines=["FOLG MIR"], sub="für mehr echte Skandale", heart=True)),
]
TOTAL = 108.2

WC.SLIDES = SLIDES
WC.TOTAL = TOTAL
WC.STARTS = [s[0] for s in SLIDES]
WC.DURS = [(WC.STARTS[i + 1] if i + 1 < len(WC.STARTS) else TOTAL) - WC.STARTS[i] for i in range(len(SLIDES))]
WC.NFR = int(round(TOTAL * WC.FPS))
WC.HQ = "mugshot.jpg"

if __name__ == "__main__":
    WC.main()
