"""3D-Platten für „UFC Roulette – Islam Makhachev“ (Blender/Cycles).

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH] [--anchors]

Neu: Oktagons mit passenden Hallen-Bannern (Houston, Abu Dhabi, Newark, New York, UFC 330)
und vielen Handylichtern, dazu ein Ringer-Gym in Machatschkala. Zelle, Bergdorf, Gedenkraum
und Spotlight kommen aus den Joshua- und Khabib-Platten (siehe build.sh).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "anthony_joshua"))
import plates as B  # noqa: E402
from plates import L, box, cyl, dof, lib, mat, new_scene, render, sign, sphere  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "conor_mcgregor"))
import importlib.util  # noqa: E402

_sp = importlib.util.spec_from_file_location("mcplates", os.path.join(ROOT, "conor_mcgregor", "plates.py"))
MP = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(MP)


def scene_gym_dag(out):
    """Ringer-Gym in Machatschkala: Matten, Seil, Wandbilder."""
    new_scene()
    B.room(None, wall_low=(0.1, 0.18, 0.35), wall_up=(0.55, 0.5, 0.42), window=True)
    box((7.5, 5.5, 0.08), (0, 0.6, 0.04), L.grunge((0.6, 0.08, 0.06), dirt=(0.3, 0.05, 0.04), scale=3, amount=0.3,
                                                     name="mat"))
    box((4.5, 3.5, 0.085), (0, 0.6, 0.045), L.grunge((0.85, 0.65, 0.1), dirt=(0.5, 0.35, 0.05), scale=3, amount=0.3,
                                                     name="matin"))
    sign("MAKHACHKALA", (0.0, 2.83, 3.05), 3.0, 0.42, (0.06, 0.05, 0.04), (1, 0.85, 0.4), size=0.22,
         border=(0.6, 0.45, 0.2))
    for k, x in enumerate((-2.9, -2.1, 2.1, 2.9)):
        box((0.6, 0.03, 0.8), (x, 2.83, 2.1), L.grunge((0.8, 0.75, 0.6), dirt=(0.4, 0.35, 0.25), scale=5,
                                                       name=f"pic{k}"))
    cyl(0.025, 4.0, (3.2, 2.2, 2.2), L.grunge((0.6, 0.5, 0.3), scale=8, name="rope"))
    cam = lib.camera(28)
    lib.look(cam, (0.0, -5.0, 1.7), (0.0, 0.8, 1.3))
    dof(cam, (0, 0.4, 1.2), 2.2)
    render(out, "gym_dag", cam, {"L": (-0.7, 0.4, 0.08), "R": (0.7, 0.4, 0.08), "C": (0, 0.4, 0.08),
                                  "back": (-1.6, 1.6, 0.08)})


def oct_(name, banner, accent, spots, screen, phones=0.2, world=(0.006, 0.006, 0.01), tint=(1, 1, 1), rig=(1, 0.95, 0.88)):
    return lambda o: MP.scene_octagon(o, name, accent=accent, spots=spots, phones=phones, world=world,
                                      crowd_tint=tint, rig=rig, banner=banner, screen_col=screen)


W_ = (1, 0.95, 0.85)
SCENES = {
    "gym_dag": scene_gym_dag,
    "oct_houston": oct_("oct_houston", "HOUSTON", (0.05, 0.15, 0.6), [(0.3, 0.5, 1.0), W_, (0.3, 0.5, 1.0)],
                        (0.08, 0.15, 0.55), 0.12),
    "oct_abu": oct_("oct_abu", "ABU DHABI", (0.75, 0.5, 0.05), [(1, 0.8, 0.35), W_, (1, 0.8, 0.35)],
                    (0.55, 0.35, 0.03), 0.25, rig=(1, 0.92, 0.8)),
    "oct_abu2": oct_("oct_abu2", "ABU DHABI", (0.4, 0.05, 0.55), [(0.7, 0.3, 1.0), W_, (0.7, 0.3, 1.0)],
                     (0.35, 0.05, 0.45), 0.3, world=(0.008, 0.004, 0.012)),
    "oct_newark": oct_("oct_newark", "NEWARK", (0.6, 0.04, 0.04), [(1, 0.25, 0.15), W_, (1, 0.25, 0.15)],
                       (0.55, 0.05, 0.03), 0.22, world=(0.012, 0.004, 0.004), tint=(1.2, 0.9, 0.85)),
    "oct_msg": oct_("oct_msg", "NEW YORK", (0.05, 0.3, 0.6), [(0.3, 0.6, 1.0), W_, (1, 0.85, 0.4), W_],
                    (0.08, 0.25, 0.55), 0.35),
    "oct_330": oct_("oct_330", "UFC 330", (0.04, 0.35, 0.12), [(0.3, 1.0, 0.45), W_, (1, 0.85, 0.3)],
                    (0.05, 0.4, 0.12), 0.3),
}


def main():
    args = sys.argv[1:]
    if "--anchors" in args:
        args.remove("--anchors")
        B.ANCHORS_ONLY = True
    if "--samples" in args:
        i = args.index("--samples")
        B.SAMPLES = int(args[i + 1])
        del args[i:i + 2]
    if "--res" in args:
        i = args.index("--res")
        B.RES = tuple(int(v) for v in args[i + 1].split("x"))
        del args[i:i + 2]
    B.FONTS, out = args[0], args[1]
    names = args[2:] or list(SCENES)
    os.makedirs(out, exist_ok=True)
    for n in names:
        if os.path.exists(os.path.join(out, n + ".json")) and not B.ANCHORS_ONLY:
            continue
        B.R.seed(7)
        SCENES[n](out)
        print("PLATTE", n, flush=True)


if __name__ == "__main__":
    main()
