"""Rendert einen Shot als PNG-Sequenz (globale Framenummern).

python render.py <shot> <workdir> <framesdir> [--preview a,b,c] [--samples N]
--preview: nur diese relativen Zeitpunkte (0..1) des Shots rendern
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import common as C  # noqa: E402
import lib  # noqa: E402
import shots  # noqa: E402


def main():
    args = sys.argv[1:]
    shot, work, out = args[0], args[1], args[2]
    preview = None
    samples = 3
    if "--preview" in args:
        preview = [float(x) for x in args[args.index("--preview") + 1].split(",")]
    if "--samples" in args:
        samples = int(args[args.index("--samples") + 1])
    fonts = os.environ.get("FONTS_DIR", os.path.join(work, "fonts"))
    lib.setup({"sign": os.path.join(fonts, "Mont800.ttf")}, res=(576, 1024), samples=samples)
    info = C.shot_info(work, shot)
    update = shots.SHOTS[shot](info)
    sc = bpy.context.scene
    n = info["f1"] - info["f0"]
    if preview is not None:
        frames = sorted({min(n - 1, int(p * (n - 1))) for p in preview})
    else:
        frames = range(n)
    os.makedirs(out, exist_ok=True)
    t_start = time.time()
    done = 0
    for i in frames:
        g = info["f0"] + i
        path = os.path.join(out, f"{shot}_{i:04d}.png" if preview is not None else f"f{g:05d}.png")
        if preview is None and os.path.exists(path):
            continue
        update(i, i / C.FPS)
        sc.frame_set(g)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        done += 1
    dt = time.time() - t_start
    print(f"SHOT {shot}: {done} Frames in {dt:.1f}s ({dt / max(1, done):.2f}s/Frame)", flush=True)


if __name__ == "__main__":
    main()
