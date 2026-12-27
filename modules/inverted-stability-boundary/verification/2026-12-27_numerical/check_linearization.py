"""Check 1: linearisation of the dimensionless equation of motion at phi = pi.

Premise (kapitza-pendulum-eom):  phi'' = -(k - eps*cos(tau)) * sin(phi)
Claim:  with x = phi - pi,       x''   =  (k - eps*cos(tau)) * x  to first order.

(a) the remainder  f(pi + x, tau) - (k - eps*cos(tau)) x  shrinks like x^3,
(b) d f / d phi at phi = pi (central difference) equals (k - eps*cos(tau)),
(c) f(pi, tau) = 0 (phi = pi is an equilibrium for every tau),
(d) sympy series of f around phi = pi.
"""
import math
import os
import random

import sympy as sp

HERE = os.path.dirname(os.path.abspath(__file__))
lines = []


def out(s=""):
    print(s)
    lines.append(s)


def f(phi, tau, k, eps):
    return -(k - eps * math.cos(tau)) * math.sin(phi)


random.seed(20261227)
samples = [(random.uniform(1e-4, 0.1), random.uniform(0.0, 0.7),
            random.uniform(0.0, 2 * math.pi)) for _ in range(200)]

out("(a) remainder |f(pi+x) - c x| / |x|^3, c = k - eps cos(tau); expected |c|/6")
out("    x        max over samples of | ratio - |c|/6 | / (|c|/6)")
for x in (1e-1, 3e-2, 1e-2, 3e-3, 1e-3):
    worst = 0.0
    for k, eps, tau in samples:
        c = k - eps * math.cos(tau)
        if abs(c) < 1e-3:
            continue
        rem = f(math.pi + x, tau, k, eps) - c * x
        ratio = abs(rem) / abs(x) ** 3
        worst = max(worst, abs(ratio - abs(c) / 6) / (abs(c) / 6))
    out(f"    {x:7.0e}  {worst:.3e}")

out()
out("(b) central difference of f in phi at phi = pi versus c")
worst = 0.0
h = 1e-5
for k, eps, tau in samples:
    c = k - eps * math.cos(tau)
    d = (f(math.pi + h, tau, k, eps) - f(math.pi - h, tau, k, eps)) / (2 * h)
    worst = max(worst, abs(d - c))
out(f"    max |df/dphi - c| over {len(samples)} samples = {worst:.3e}")

out()
worst = max(abs(f(math.pi, tau, k, eps)) for k, eps, tau in samples)
out(f"(c) max |f(pi, tau)| over samples = {worst:.3e}")

out()
x, k, eps, tau = sp.symbols("x k varepsilon tau", real=True)
expr = -(k - eps * sp.cos(tau)) * sp.sin(sp.pi + x)
ser = sp.series(expr, x, 0, 4).removeO()
out("(d) sympy series of -(k - eps cos tau) sin(pi + x) in x up to x^3:")
out("    " + str(sp.factor(ser)))
lin = sp.simplify(sp.diff(expr, x).subs(x, 0) - (k - eps * sp.cos(tau)))
out(f"    d/dx at x=0 minus (k - eps cos tau) = {lin}")

with open(os.path.join(HERE, "out_linearization.txt"), "w") as fh:
    fh.write("\n".join(lines) + "\n")
