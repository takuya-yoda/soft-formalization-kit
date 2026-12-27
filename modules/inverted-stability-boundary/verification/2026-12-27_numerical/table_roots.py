"""Check 2: the table of eps_-(k), eps_+(k).

eps_-(k): smallest eps > 0 with T(k, eps) = +2
eps_+(k): smallest eps > 0 with T(k, eps) = -2

Three independent computations:
  A. ODE integration with scipy DOP853 (rtol 1e-13) + brentq
  B. ODE integration with own RK4 (4000 and 8000 steps) + brentq
  C. Fourier (Hill) matrix eigenvalue problem (no ODE integration)
plus D. scipy.special Mathieu characteristic values:
      a_0(2 eps) = -4k  (lower),  b_1(2 eps) = -4k  (upper)
and E. bracketing: T(k, e_tab -+ 5e-6) - target changes sign,
      i.e. the root rounds to the tabulated 5 decimals.
"""
import os

from scipy.optimize import brentq
from scipy.special import mathieu_a, mathieu_b

from kapitza_lin import (first_crossing, hill_roots, monodromy_dop853,
                         trace_dop853, trace_rk4)

HERE = os.path.dirname(os.path.abspath(__file__))
lines = []


def out(s=""):
    print(s)
    lines.append(s)


TABLE = [
    (0.001, 0.04474, 0.45570),
    (0.005, 0.10022, 0.46241),
    (0.01, 0.14204, 0.47077),
    (0.02, 0.20174, 0.48745),
    (0.05, 0.32304, 0.53700),
    (0.1, 0.46620, 0.61817),
]


def rk4_scalar(n):
    return lambda k, e: float(trace_rk4(k, e, n))


def mathieu_roots(k):
    lo = brentq(lambda e: mathieu_a(0, 2 * e) + 4 * k, 1e-6, 1.0, xtol=1e-13)
    hi = brentq(lambda e: mathieu_b(1, 2 * e) + 4 * k, 1e-6, 1.0, xtol=1e-13)
    return lo, hi


all_ok = True
max_spread = 0.0
for k, tab_lo, tab_hi in TABLE:
    out(f"k = {k}")
    hill_lo, hill_hi = hill_roots(k)
    hill_lo2, hill_hi2 = hill_roots(k, n_modes=30)
    mat_lo, mat_hi = mathieu_roots(k)
    for name, target, tab, hill, hill2, mat in (
            ("eps_-", +2.0, tab_lo, hill_lo, hill_lo2, mat_lo),
            ("eps_+", -2.0, tab_hi, hill_hi, hill_hi2, mat_hi)):
        r_a = first_crossing(k, target, trace_dop853)
        r_b1 = first_crossing(k, target, rk4_scalar(4000))
        r_b2 = first_crossing(k, target, rk4_scalar(8000))
        vals = [r_a, r_b1, r_b2, hill, hill2, mat]
        spread = max(vals) - min(vals)
        max_spread = max(max_spread, spread)
        rounded = [f"{v:.5f}" for v in vals]
        match = all(r == f"{tab:.5f}" for r in rounded)
        # bracketing with the DOP853 trace
        t_minus = trace_dop853(k, tab - 5e-6) - target
        t_plus = trace_dop853(k, tab + 5e-6) - target
        bracket = t_minus * t_plus < 0
        x1, v1, x2, v2 = monodromy_dop853(k, r_a)
        det = x1 * v2 - x2 * v1
        all_ok = all_ok and match and bracket
        out(f"  {name}: table {tab:.5f}")
        out(f"    A DOP853          {r_a:.10f}")
        out(f"    B RK4 N=4000      {r_b1:.10f}")
        out(f"    B RK4 N=8000      {r_b2:.10f}")
        out(f"    C Hill 121 modes  {hill:.10f}")
        out(f"    C Hill  61 modes  {hill2:.10f}")
        out(f"    D scipy Mathieu   {mat:.10f}")
        out(f"    spread of A-D     {spread:.2e}")
        out(f"    all round to table (5 decimals): {match}")
        out(f"    E T-target at table-5e-6 / table+5e-6: "
            f"{t_minus:+.3e} / {t_plus:+.3e}  sign change: {bracket}")
        out(f"    det M - 1 at root (DOP853): {det - 1:+.2e}")
    out()

out(f"largest spread among methods A-D over the table: {max_spread:.2e}")
out(f"all 12 table entries reproduced to 5 decimals: {all_ok}")

with open(os.path.join(HERE, "out_table_roots.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
