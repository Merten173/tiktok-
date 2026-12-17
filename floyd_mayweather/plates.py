"""3D-Platten für „Boxer Roulette – Floyd Mayweather“ (Blender/Cycles).

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH] [--anchors]

Neue Ringe (Atlanta 1996, Las Vegas, T-Mobile Arena mit vielen Handylichtern) und ein
Boxkeller in Grand Rapids. Zelle, Straße, Gefängniszelle, Schreibtisch, Spotlight und
Pressekonferenz kommen aus den Joshua- und McGregor-Platten (siehe build.sh).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "anthony_joshua"))
import plates as B  # noqa: E402
from plates import L, box, cyl, cyl_between, dof, lib, mat, new_scene, render, sign, sphere  # noqa: E402


def scene_gym_gr(out):
    new_scene()
    B.room(None, wall_low=(0.25, 0.08, 0.06), wall_up=(0.4, 0.36, 0.3), window=False)
    sign("GRAND RAPIDS BOXING", (0.0, 2.83, 2.45), 3.0, 0.42, (0.06, 0.05, 0.04), (1, 0.85, 0.4), size=0.2,
         border=(0.6, 0.45, 0.2))
    box((0.9, 0.03, 1.2), (-2.4, 2.84, 1.95), L.grunge((0.85, 0.8, 0.65), dirt=(0.5, 0.42, 0.3), scale=5, name="poster"))
    sign("FIGHT NIGHT", (-2.4, 2.82, 2.3), 0.8, 0.18, (0.55, 0.06, 0.04), (1, 0.95, 0.8), size=0.1)
    for k, x in enumerate((2.0, 2.3, 2.6)):
        sphere(0.12, (x, 2.78, 1.9), mat((0.6, 0.04, 0.03) if k != 1 else (0.05, 0.1, 0.5), 0.4))
    # Speedbag-Plattform
    box((0.9, 0.6, 0.08), (1.6, 2.5, 2.3), L.grunge((0.3, 0.18, 0.08), scale=6, name="sbwood"))
    sphere(0.13, (1.6, 2.4, 2.05), mat((0.55, 0.05, 0.03), 0.4), scale=(1, 1, 1.3))
    box((2.2, 2.0, 0.5), (-3.2, 1.6, 0.25), mat((0.1, 0.12, 0.3), 0.6))
    for z in (0.95, 1.35):
        cyl_between((-2.1, 0.6, z), (-2.1, 2.6, z), 0.025, mat((0.7, 0.05, 0.05), 0.4))
    cyl(0.06, 1.4, (-2.1, 0.6, 0.9), mat((0.1, 0.1, 0.1), 0.4))
    cam = lib.camera(28)
    lib.look(cam, (0.0, -5.0, 1.75), (-0.05, 0.8, 1.35))
    dof(cam, (0, 0.4, 1.2), 2.2)
    render(out, "gym_gr", cam, {"kid": (0.4, 0.4, 0), "uncle": (-0.85, 0.2, 0), "C": (0, 0.3, 0)})


SCENES = {
    "gym_gr": scene_gym_gr,
    "atlanta": lambda o: B.scene_ring(o, "atlanta", "arena", canvas=(0.15, 0.28, 0.5), world=(0.02, 0.02, 0.05),
                                      ropes=((0.85, 0.65, 0.15), (0.95, 0.95, 0.95), (0.1, 0.3, 0.9)),
                                      spots=[(1, 0.85, 0.4), (0.4, 0.5, 1.0), (1, 0.85, 0.4)], phones=0.04,
                                      crowd_tint=(1.0, 1.0, 1.1), banner="ATLANTA 1996", screen_col=(0.4, 0.3, 0.05),
                                      apron=(0.08, 0.12, 0.4)),
    "vegas": lambda o: B.scene_ring(o, "vegas", "arena", world=(0.006, 0.005, 0.01), phones=0.18,
                                    ropes=((0.85, 0.65, 0.12), (0.05, 0.05, 0.05), (0.85, 0.65, 0.12)),
                                    spots=[(1, 0.8, 0.35), (1, 0.95, 0.85), (1, 0.8, 0.35)], banner="LAS VEGAS",
                                    screen_col=(0.5, 0.35, 0.05), apron=(0.05, 0.05, 0.05), logo=(0.75, 0.55, 0.1)),
    "tmobile": lambda o: B.scene_ring(o, "tmobile", "arena", world=(0.008, 0.004, 0.012), phones=0.3,
                                      ropes=((0.05, 0.05, 0.05), (0.85, 0.65, 0.12), (0.05, 0.05, 0.05)),
                                      spots=[(0.7, 0.3, 1.0), (1, 0.95, 0.85), (0.3, 0.8, 0.4), (1, 0.95, 0.85)],
                                      banner="LAS VEGAS 2017", screen_col=(0.35, 0.08, 0.45), apron=(0.04, 0.04, 0.05),
                                      logo=(0.75, 0.55, 0.1)),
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
