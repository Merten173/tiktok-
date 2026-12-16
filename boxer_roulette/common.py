"""Gemeinsame Daten für Render und Overlay (Timeline, Roulette-Kamerapfad)."""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30

# Zellen im Roulette: (Name, ausgebrochen?)
CELLS = [
    ("ALI", False), ("FOREMAN", False), ("SCHMELING", True), ("FURY", False),
    ("MASKE", False), ("FRAZIER", True), ("KLITSCHKO", False), ("LEWIS", False),
    ("HOLMES", True), ("MARCIANO", False), ("LISTON", False), ("JOHNSON", True),
    ("WILDER", False), ("JOSHUA", False), ("DEMPSEY", True), ("LOUIS", False),
    ("TYSON", True), ("USYK", False), ("BOWE", False), ("FURY", False),
]
TARGET = 16
PITCH = 2.4
ROLL = 120          # Frames bis die Zeigerlinie steht
START_CELL = 1.6


def roulette_x(f):
    """Kamera-x im Roulette (Frame f ab 0)."""
    x0, x1 = START_CELL * PITCH, TARGET * PITCH
    t = min(1.0, f / ROLL)
    e = 1 - (1 - t) ** 3.2
    return x0 + (x1 - x0) * e


def load_timeline(work):
    with open(os.path.join(work, "timeline.json")) as fh:
        return json.load(fh)


def shot_info(work, shot):
    tl = load_timeline(work)
    for s in tl["shots"]:
        if s["shot"] == shot:
            return s
    raise KeyError(shot)


def word_time(info, word, default=None):
    """Zeit (s, relativ zum Shotbeginn) des ersten Worts, das 'word' enthält."""
    t0 = info["f0"] / FPS
    for w in info["words"]:
        if word.lower() in w["w"].lower():
            return w["t0"] - t0
    if default is None:
        raise KeyError(word)
    return default
