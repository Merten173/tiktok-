"""Rendert Frames der Lost & Found-Geschichte.

  python render.py <out_dir> <start> <end> [step] [--res 540x960] [--samples 10] [--times 1.0,2.5]
Frame n = Zeit n/30 s. Vorhandene Frames werden übersprungen.
Umgebung: FONTS_DIR (Anton.ttf, Mont800.ttf), LF_TEX (Ordner für erzeugte Texturen).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402

import lf_world as BW  # noqa: E402
import lf_shots as SH  # noqa: E402

args = sys.argv[1:]
opt = {}
for k in ("--res", "--samples", "--times"):
    if k in args:
        i = args.index(k)
        opt[k] = args[i + 1]
        del args[i:i + 2]
out = args[0]
os.makedirs(out, exist_ok=True)
res = tuple(int(x) for x in opt.get("--res", "540x960").split("x"))
fonts = os.environ.get("FONTS_DIR", "/tmp/fonts")
sc = BW.build(res=res, samples=int(opt.get("--samples", 10)), fonts=fonts,
              texdir=os.environ.get("LF_TEX", os.path.join(out, "..", "tex")))
if "--times" in opt:
    frames = [round(float(x) * 30) for x in opt["--times"].split(",")]
else:
    a, b = int(args[1]), int(args[2])
    st = int(args[3]) if len(args) > 3 else 1
    frames = list(range(a, b + 1, st))
for f in frames:
    path = os.path.join(out, f"f{f:05d}.png")
    if os.path.exists(path):
        continue
    t = f / 30.0
    name = SH.apply(t)
    sc.frame_current = f
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"FRAME {f} t={t:.2f} {name} {time.time() - t0:.1f}s", flush=True)
