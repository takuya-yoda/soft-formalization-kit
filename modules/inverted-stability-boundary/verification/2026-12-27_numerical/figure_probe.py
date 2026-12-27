"""Probe of boundary.png: size, dominant colours, grid-line rows and columns.

Run from the repository root. Used only to set up figure_compare.py.
"""
from collections import Counter

import numpy as np
from PIL import Image

IMG = "modules/inverted-stability-boundary/boundary.png"

im = Image.open(IMG).convert("RGB")
a = np.asarray(im).astype(int)
h, w, _ = a.shape
print("size (w, h):", w, h)
cnt = Counter(map(tuple, a.reshape(-1, 3)))
print("most common colours:")
for col, n in cnt.most_common(12):
    print("   ", col, n)

# strongly blue pixels (the solid curves)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
blue = (b > 180) & (r < 90) & (g < 160)
ys, xs = np.nonzero(blue)
print("strong-blue pixels:", blue.sum(), "x range", xs.min(), xs.max(),
      "y range", ys.min(), ys.max())

# grid lines: rows / columns where a light-grey colour dominates
grey = (np.abs(r - g) < 6) & (np.abs(g - b) < 6) & (r > 215) & (r < 245)
rows = grey.sum(axis=1)
cols = grey.sum(axis=0)
print("rows with many grey pixels:",
      [(int(i), int(rows[i])) for i in np.nonzero(rows > 0.5 * w)[0]])
print("cols with many grey pixels:",
      [(int(i), int(cols[i])) for i in np.nonzero(cols > 0.5 * h)[0]])
for x in (200, 600, 1000, 1389):
    col = blue[:, x]
    idx = np.nonzero(col)[0]
    print("x =", x, "strong-blue rows:", idx.tolist())
