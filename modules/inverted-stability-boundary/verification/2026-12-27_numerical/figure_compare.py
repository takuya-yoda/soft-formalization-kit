"""Check 4: the curves drawn in boundary.png versus computed eps_-(k), eps_+(k).

Run from the repository root. The two solid blue curves are read off the image
column by column (centre of each run of strong-blue pixels), converted to
(k, eps) with the grid lines as calibration, and compared with the roots from
the Fourier (Hill) matrix. The light-blue shading is checked to lie between
the two curves.
"""
import os

import numpy as np
from PIL import Image

from kapitza_lin import hill_roots

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = "modules/inverted-stability-boundary/boundary.png"
lines = []


def out(s=""):
    print(s)
    lines.append(s)


a = np.asarray(Image.open(IMG).convert("RGB")).astype(int)
h, w, _ = a.shape
r, g, b = a[..., 0], a[..., 1], a[..., 2]

# --- calibration from grid lines (pixel i has its centre at i + 0.5)
grey = (np.abs(r - g) < 6) & (np.abs(g - b) < 6) & (r > 215) & (r < 245)


def line_centres(counts, thresh):
    idx = np.nonzero(counts > thresh)[0]
    groups, cur = [], [idx[0]]
    for i in idx[1:]:
        if i == cur[-1] + 1:
            cur.append(i)
        else:
            groups.append(cur)
            cur = [i]
    groups.append(cur)
    return [float(np.mean(gr)) + 0.5 for gr in groups]


rows = line_centres(grey.sum(axis=1), 0.5 * w)
cols = line_centres(grey.sum(axis=0), 0.5 * h)
out(f"image size {w} x {h}")
out(f"grid-line rows (centres): {rows}")
out(f"grid-line cols (centres): {cols}")
# visible full grid lines: eps = 0.7, 0.6, 0.2, 0.1, 0.0 ; k = 0.04, 0.06, 0.08, 0.10
eps_ticks = np.array([0.7, 0.6, 0.2, 0.1, 0.0])
k_ticks = np.array([0.04, 0.06, 0.08, 0.10])
assert len(rows) == len(eps_ticks) and len(cols) == len(k_ticks)
py = np.polyfit(rows, eps_ticks, 1)
px = np.polyfit(cols, k_ticks, 1)
out(f"eps = {py[0]:.8f} * row + {py[1]:.6f};  residual "
    f"{np.max(np.abs(np.polyval(py, rows) - eps_ticks)):.2e}")
out(f"k   = {px[0]:.9f} * col + {px[1]:.6f};  residual "
    f"{np.max(np.abs(np.polyval(px, cols) - k_ticks)):.2e}")
out(f"one pixel = {abs(py[0]):.5f} in eps, {abs(px[0]):.6f} in k")

# --- curves
blue = (b > 180) & (r < 90) & (g < 160)
shade = (np.abs(r - 228) <= 3) & (np.abs(g - 239) <= 3) & (np.abs(b - 251) <= 3)


def runs(col):
    idx = np.nonzero(col)[0]
    if len(idx) == 0:
        return []
    groups, cur = [], [idx[0]]
    for i in idx[1:]:
        if i == cur[-1] + 1:
            cur.append(i)
        else:
            groups.append(cur)
            cur = [i]
    groups.append(cur)
    return groups


recs = []
shade_bad = 0
shade_cols = 0
for x in range(w):
    k = float(np.polyval(px, x + 0.5))
    if not (0.002 <= k <= 0.0995):
        continue
    gr = runs(blue[:, x])
    if len(gr) != 2:
        out(f"column {x} (k = {k:.4f}): {len(gr)} blue runs, skipped")
        continue
    up = float(np.polyval(py, np.mean(gr[0]) + 0.5))
    lo = float(np.polyval(py, np.mean(gr[1]) + 0.5))
    e_lo, e_hi = hill_roots(k, n_modes=30)
    recs.append((k, lo, e_lo, up, e_hi, len(gr[1]), len(gr[0])))
    sh = np.nonzero(shade[:, x])[0]
    if len(sh):
        shade_cols += 1
        # one pixel of tolerance: the anti-aliased edge of a curve can take
        # the shading colour
        if sh.min() < gr[0][0] - 1 or sh.max() > gr[1][-1] + 1:
            shade_bad += 1

rec = np.array(recs)
d_lo = rec[:, 1] - rec[:, 2]
d_up = rec[:, 3] - rec[:, 4]
out(f"columns compared: {len(rec)}  (k from {rec[0, 0]:.4f} to {rec[-1, 0]:.4f})")
out(f"line thickness in pixels: lower {rec[:, 5].min():.0f}-{rec[:, 5].max():.0f}, "
    f"upper {rec[:, 6].min():.0f}-{rec[:, 6].max():.0f}")
out(f"lower curve, image - computed: max abs {np.max(np.abs(d_lo)):.5f}, "
    f"mean {np.mean(d_lo):+.5f}  (worst at k = {rec[np.argmax(np.abs(d_lo)), 0]:.4f})")
out(f"upper curve, image - computed: max abs {np.max(np.abs(d_up)):.5f}, "
    f"mean {np.mean(d_up):+.5f}  (worst at k = {rec[np.argmax(np.abs(d_up)), 0]:.4f})")
out(f"columns with shading: {shade_cols}; shading more than one pixel outside "
    f"the two curves in {shade_bad} of them")
out()
out("    k        lower(image) lower(comp)  upper(image) upper(comp)")
for kk in (0.005, 0.01, 0.02, 0.04, 0.05, 0.06, 0.08, 0.099):
    i = int(np.argmin(np.abs(rec[:, 0] - kk)))
    out(f"    {rec[i, 0]:.5f}  {rec[i, 1]:.4f}       {rec[i, 2]:.4f}       "
        f"{rec[i, 3]:.4f}       {rec[i, 4]:.4f}")

with open(os.path.join(HERE, "out_figure_compare.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
