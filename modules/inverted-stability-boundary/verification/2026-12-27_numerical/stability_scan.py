"""Check 3: stability for eps_-(k) < eps < eps_+(k) on 0 < k <= 0.1.

(1) Grid scan of T(k, eps) on 0 <= eps <= 0.7 (the range of the figure):
      eps < eps_-          -> T > +2
      eps_- < eps < eps_+  -> |T| < 2
      eps_+ < eps <= 0.7   -> T < -2
    and eps_- < eps_+ for every k, exactly one crossing of +2 and of -2.
(2) Boundedness itself, at sample points: eigenvalues of the monodromy matrix,
    max_n |M^n| over many periods, and direct long integration.
(3) Wider scan 0 <= eps <= 6 (outside the figure) listing where |T| < 2.
"""
import math
import os

import numpy as np
from scipy.integrate import solve_ivp

from kapitza_lin import (TWO_PI, hill_roots, monodromy_dop853, trace_rk4)

HERE = os.path.dirname(os.path.abspath(__file__))
lines = []


def out(s=""):
    print(s)
    lines.append(s)


# ---------------------------------------------------------------- (1)
k_grid = np.unique(np.concatenate([
    np.logspace(-6, -1, 251),
    np.linspace(0.0005, 0.1, 200),
]))
d_eps = 5e-4
eps_grid = np.arange(0.0, 0.7 + 0.5 * d_eps, d_eps)
K, E = np.meshgrid(k_grid, eps_grid, indexing="ij")
T = trace_rk4(K, E, 2000)
T_fine = trace_rk4(K[::25], E[::25], 4000)
out("(1) grid scan")
out(f"    k: {len(k_grid)} values in [{k_grid[0]:.1e}, {k_grid[-1]:.3f}]"
    f"; eps: {len(eps_grid)} values in [0, 0.7], step {d_eps}")
out(f"    RK4 2000 vs 4000 steps, max |dT| on a sub-grid: "
    f"{np.max(np.abs(T[::25] - T_fine)):.2e}")

lo = np.empty(len(k_grid))
hi = np.empty(len(k_grid))
for i, k in enumerate(k_grid):
    lo[i], hi[i] = hill_roots(float(k))

margin = 1e-9
below = E < (lo[:, None] - margin)
inside = (E > lo[:, None] + margin) & (E < hi[:, None] - margin)
above = E > (hi[:, None] + margin)
out(f"    eps_- < eps_+ for every k: {bool(np.all(lo < hi))}"
    f"   (min gap {np.min(hi - lo):.5f} at k = {k_grid[np.argmin(hi - lo)]:.4f})")
out(f"    points with eps < eps_-: {below.sum()},  all T > 2: "
    f"{bool(np.all(T[below] > 2))},  min (T-2) = {np.min(T[below] - 2):.3e}")
out(f"    points with eps_- < eps < eps_+: {inside.sum()},  all |T| < 2: "
    f"{bool(np.all(np.abs(T[inside]) < 2))},  max |T| = "
    f"{np.max(np.abs(T[inside])):.9f}")
out(f"    points with eps_+ < eps <= 0.7: {above.sum()},  all T < -2: "
    f"{bool(np.all(T[above] < -2))},  max (T+2) = {np.max(T[above] + 2):.3e}")

n_up = np.sum(np.diff(np.sign(T - 2), axis=1) != 0, axis=1)
n_dn = np.sum(np.diff(np.sign(T + 2), axis=1) != 0, axis=1)
out(f"    sign changes of T-2 per k on the grid: min {n_up.min()}, max {n_up.max()}")
out(f"    sign changes of T+2 per k on the grid: min {n_dn.min()}, max {n_dn.max()}")
i_up = np.argmax(np.diff(np.sign(T - 2), axis=1) != 0, axis=1)
i_dn = np.argmax(np.diff(np.sign(T + 2), axis=1) != 0, axis=1)
ok_up = np.all((eps_grid[i_up] <= lo + 1e-12) & (lo <= eps_grid[i_up + 1] + 1e-12))
ok_dn = np.all((eps_grid[i_dn] <= hi + 1e-12) & (hi <= eps_grid[i_dn + 1] + 1e-12))
out(f"    Hill-matrix roots lie in the grid cell of the first sign change: "
    f"lower {bool(ok_up)}, upper {bool(ok_dn)}")
out(f"    T decreasing in eps on the whole grid: "
    f"{bool(np.all(np.diff(T, axis=1) < 0))}")
out(f"    T(k, 0) = 2 cosh(2 pi sqrt k): max abs diff "
    f"{np.max(np.abs(T[:, 0] - 2 * np.cosh(TWO_PI * np.sqrt(k_grid)))):.2e}")
out(f"    eps_- / sqrt(2k): min {np.min(lo / np.sqrt(2 * k_grid)):.6f}, "
    f"max {np.max(lo / np.sqrt(2 * k_grid)):.6f}")
out()

# ---------------------------------------------------------------- (2)
out("(2) boundedness at sample points (linearised equation)")
out("    k       eps        where            T          |lambda|max   "
    "max_n|M^n| (n<=20000)   max|x| over 300 periods")


def long_max(k, eps, periods=300):
    def rhs(t, y):
        c = k - eps * math.cos(t)
        return [y[1], c * y[0], y[3], c * y[2]]

    big = 0.0
    y = [1.0, 0.0, 0.0, 1.0]
    chunk = 20
    for j in range(periods // chunk):
        t0 = j * chunk * TWO_PI
        t1 = t0 + chunk * TWO_PI
        sol = solve_ivp(rhs, (t0, t1), y, method="DOP853", rtol=1e-11,
                        atol=1e-13, max_step=0.05)
        big = max(big, float(np.max(np.abs(sol.y[[0, 2]]))))
        y = sol.y[:, -1]
        if big > 1e12:
            break
    return big


for k in (0.001, 0.01, 0.05, 0.1):
    e_lo, e_hi = hill_roots(k)
    pts = [
        (e_lo - 2e-3, "below eps_-"),
        (e_lo + 2e-3, "just above eps_-"),
        (0.5 * (e_lo + e_hi), "middle"),
        (e_hi - 2e-3, "just below eps_+"),
        (e_hi + 2e-3, "above eps_+"),
    ]
    for eps, where in pts:
        x1, v1, x2, v2 = monodromy_dop853(k, eps)
        m = np.array([[x1, x2], [v1, v2]])
        lam = np.max(np.abs(np.linalg.eigvals(m)))
        p = np.eye(2)
        big = 1.0
        for n in range(20000):
            p = m @ p
            big = max(big, float(np.max(np.abs(p))))
            if big > 1e12:
                break
        lm = long_max(k, eps)
        out(f"    {k:<7g} {eps:.6f}   {where:<16s} {x1 + v2:+.6f}  "
            f"{lam:.9f}   {big:12.4e}            {lm:12.4e}")
out()

# ---------------------------------------------------------------- (3)
out("(3) wider scan 0 <= eps <= 6, step 1e-3: intervals with |T| < 2")
eps_wide = np.arange(0.0, 6.0 + 5e-4, 1e-3)
for k in (0.001, 0.005, 0.01, 0.02, 0.05, 0.1):
    tw = trace_rk4(k, eps_wide, 6000)
    tw2 = trace_rk4(k, eps_wide[::50], 12000)
    st = np.abs(tw) < 2
    edges = np.flatnonzero(np.diff(st.astype(int)) != 0)
    segs = []
    start = None
    for j in range(len(st)):
        if st[j] and start is None:
            start = j
        if (not st[j]) and start is not None:
            segs.append((eps_wide[start], eps_wide[j - 1]))
            start = None
    if start is not None:
        segs.append((eps_wide[start], eps_wide[-1]))
    txt = ", ".join(f"[{a:.3f}, {b:.3f}]" for a, b in segs)
    conv = np.max(np.abs(tw[::50] - tw2) / (1 + np.abs(tw2)))
    out(f"    k = {k:<6g} grid points with |T|<2: {txt}"
        f"   (RK4 6000 vs 12000 steps, max rel dT {conv:.1e})")

with open(os.path.join(HERE, "out_stability_scan.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
