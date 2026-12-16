"""Testbild im 2,5D-Look: Jugendheim (Tryon) mit flachem Tyson + Bobby.

python test_25d.py <parts_dir> <fonts_dir> <out.png> [samples]
"""
import math
import sys

import bpy  # noqa: F401  (vor bmesh)

import lib
import look25d as L
from lib import box, cyl, cyl_between, sphere, emission, mat, point_light, area_light, sign

parts_dir, fonts, out = sys.argv[1:4]
samples = int(sys.argv[4]) if len(sys.argv) > 4 else 24

import os
lib.setup({"sign": os.path.join(fonts, "Mont800.ttf")}, res=(576, 1024), samples=samples)
sc = bpy.context.scene

lib.world_gradient((0.5, 0.42, 0.3), (0.5, 0.42, 0.3), 0.08)

# --- Raum mit Abnutzung ---
floor = L.grunge((0.42, 0.33, 0.3), dirt=(0.2, 0.16, 0.13), scale=1.5, amount=0.5, name="floor")  # Beton
_t = L.tiles((0.42, 0.36, 0.28), scale=1.4, name="floor")
box((14, 10, 0.2), (0, 0, -0.1), floor)
wall_low = L.chipped((0.05, 0.24, 0.21), (0.55, 0.5, 0.4), scale=2.5, name="wl")
wall_up = L.grunge((0.45, 0.38, 0.26), dirt=(0.18, 0.14, 0.09), scale=1.8, amount=0.55, name="wu")
box((14, 10, 0.2), (0, 0, 4.4), L.grunge((0.35, 0.3, 0.22), dirt=(0.12, 0.1, 0.07), scale=1.2, amount=0.6, name="ceil"))
box((14, 0.3, 1.3), (0, 3.0, 0.65), wall_low)
box((14, 0.32, 0.08), (0, 2.99, 1.32), mat((0.05, 0.13, 0.12), 0.5))
box((14, 0.3, 3.2), (0, 3.0, 2.9), wall_up)
box((0.3, 10, 4.5), (-4.2, 0, 2.25), wall_up)
box((0.3, 10, 4.5), (4.2, 0, 2.25), wall_up)
# Fenster mit Gittern (warmes Gegenlicht)
for wx in (-2.6, 2.6):
    box((1.5, 0.05, 1.4), (wx, 2.84, 2.5), emission((1.0, 0.85, 0.6), 1.6))
    box((1.7, 0.1, 0.12), (wx, 2.8, 1.75), L.grunge((0.6, 0.58, 0.52), scale=4, name="sill"))
    for b in range(6):
        cyl(0.025, 1.4, (wx - 0.6 + b * 0.24, 2.78, 2.5), mat((0.15, 0.15, 0.15), 0.4, 0.8))
# Bank, Kisten
wood = L.grunge((0.38, 0.22, 0.1), scale=6, amount=0.3, name="wood")
box((2.0, 0.45, 0.08), (-2.4, 2.4, 0.45), wood)
for bx in (-3.2, -1.6):
    box((0.08, 0.4, 0.45), (bx, 2.4, 0.22), wood)
box((0.7, 0.6, 0.6), (3.1, 2.3, 0.3), wood)
box((0.6, 0.5, 0.45), (3.2, 2.3, 0.82), wood, rot=(0, 0, 0.2))
box((1.0, 0.6, 0.05), (-3.0, 1.2, 0.78), wood)
for tx in (-3.4, -2.6):
    for ty in (0.95, 1.45):
        box((0.05, 0.05, 0.76), (tx, ty, 0.38), wood)
box((0.45, 0.25, 0.3), (-3.0, 1.25, 0.96), L.grunge((0.5, 0.18, 0.08), scale=9, rough=0.4, name="radio"))
box((0.2, 0.02, 0.12), (-3.05, 1.12, 0.98), emission((1, 0.6, 0.25), 3))
box((0.9, 0.03, 1.2), (-1.3, 2.84, 2.2), L.grunge((0.85, 0.8, 0.65), dirt=(0.5, 0.42, 0.3), scale=5, name="poster"))
sign("GOLDEN GLOVES", (-1.3, 2.82, 2.55), 0.8, 0.18, (0.55, 0.06, 0.04), (1, 0.95, 0.8), size=0.09)
# Hängelampen
for lx, ly in ((-1.4, 0.2), (1.6, 1.4)):
    cyl_between((lx, ly, 4.5), (lx, ly, 3.4), 0.01, mat((0.1, 0.1, 0.1)))
    cyl(0.3, 0.25, (lx, ly, 3.3), L.grunge((0.2, 0.35, 0.3), scale=8, name="shade"), r2=0.05)
    sphere(0.08, (lx, ly, 3.15), emission((1, 0.8, 0.5), 40))
    point_light((lx, ly, 3.05), 300, (1, 0.7, 0.4), radius=0.08)
area_light((-1.5, -5, 3.2), (0, 1, 0.8), 110, 2.5, (1, 0.85, 0.65))
area_light((0, 2.5, 3.0), (0, -1, 0.5), 70, 3, (1, 0.8, 0.55))  # Fenster-Gegenlicht
sign("TRYON SCHOOL FOR BOYS", (0.0, 2.83, 2.95), 2.9, 0.42, (0.06, 0.05, 0.04), (1, 0.85, 0.4),
     size=0.22, border=(0.6, 0.45, 0.2))
# Boxsack
bag = lib.empty("bag", (1.35, 1.1, 3.5))
cyl_between((0, 0, 0), (0, 0, -0.9), 0.012, mat((0.2, 0.2, 0.2), 0.4, 1.0), bag)
cyl(0.27, 1.1, (0, 0, -1.45), L.grunge((0.55, 0.05, 0.03), dirt=(0.2, 0.05, 0.03), scale=5,
                                       rough=0.5, name="bag"), bag)
cyl(0.275, 0.08, (0, 0, -1.0), mat((0.05, 0.05, 0.05), 0.4), bag)

# --- flache Figuren ---
P = lambda n: f"{parts_dir}/{n}.png"  # noqa: E731
kid = L.FlatChar({"head": P("kid_head"), "body": P("kid_body"), "arm": P("kid_arm")},
                 (0.55, 0.5, 0), height=1.65, name="kid")
bob = L.FlatChar({"head": P("bob_head"), "body": P("bob_body"), "arm": P("bob_arm")},
                 (-0.75, 0.3, 0), height=1.95, name="bob")
kid.arm(0, -1.75)
kid.arm(1, -1.6)
bob.arm(1, 0.12)
bob.arm(0, 0.05)

cam = lib.camera(26)
lib.look(cam, (0.0, -5.0, 1.75), (-0.05, 0.8, 1.35))
L.dof(cam, kid.root, 2.0)
cam.data.dof.focus_distance = 5.5
cam.data.dof.focus_object = None

sc.render.filepath = out
bpy.ops.render.render(write_still=True)
