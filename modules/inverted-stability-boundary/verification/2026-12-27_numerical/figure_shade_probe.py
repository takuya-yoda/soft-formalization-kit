"""Probe: where light-blue shading pixels fall outside the two solid curves.

Run from the repository root. Diagnostic for figure_compare.py.
"""
import numpy as np
from PIL import Image

IMG = "modules/inverted-stability-boundary/boundary.png"
a = np.asarray(Image.open(IMG).convert("RGB")).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
blue = (b > 180) & (r < 90) & (g < 160)
shade = (np.abs(r - 228) <= 3) & (np.abs(g - 239) <= 3) & (np.abs(b - 251) <= 3)
bad = []
for x in range(160, 1385):
    bl = np.nonzero(blue[:, x])[0]
    sh = np.nonzero(shade[:, x])[0]
    out_rows = sh[(sh < bl.min()) | (sh > bl.max())]
    if len(out_rows):
        bad.append((x, int(bl.min()), int(bl.max()), out_rows.tolist()))
print("columns with shading outside:", len(bad))
for rec in bad[:8] + bad[-4:]:
    x, top, bot, rows = rec
    print("x", x, "curve rows", top, bot, "outside rows", rows,
          "colours", [tuple(int(v) for v in a[y, x]) for y in rows[:4]])
print("x range of such columns:", bad[0][0], bad[-1][0])
