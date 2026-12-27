"""Shared helpers for the numerical check of inverted-stability-boundary.

Linearised equation (claim):  x'' = (k - eps*cos(tau)) x
Monodromy trace:              T(k, eps) = x1(2 pi) + x2'(2 pi)
"""
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

TWO_PI = 2.0 * math.pi


def monodromy_rk4(k, eps, n_steps=4000):
    """Fundamental matrix at tau = 2 pi by classical RK4.

    k and eps may be floats or numpy arrays (broadcast together).
    Returns (x1, v1, x2, v2) at tau = 2 pi, where (x1, v1) starts from (1, 0)
    and (x2, v2) starts from (0, 1).
    """
    k = np.asarray(k, dtype=float)
    eps = np.asarray(eps, dtype=float)
    shape = np.broadcast(k, eps).shape
    x1 = np.ones(shape)
    v1 = np.zeros(shape)
    x2 = np.zeros(shape)
    v2 = np.ones(shape)
    h = TWO_PI / n_steps
    for i in range(n_steps):
        t0 = i * h
        c0 = k - eps * math.cos(t0)
        cm = k - eps * math.cos(t0 + 0.5 * h)
        c1 = k - eps * math.cos(t0 + h)
        new = []
        for x, v in ((x1, v1), (x2, v2)):
            k1x, k1v = v, c0 * x
            k2x, k2v = v + 0.5 * h * k1v, cm * (x + 0.5 * h * k1x)
            k3x, k3v = v + 0.5 * h * k2v, cm * (x + 0.5 * h * k2x)
            k4x, k4v = v + h * k3v, c1 * (x + h * k3x)
            xn = x + h / 6.0 * (k1x + 2 * k2x + 2 * k3x + k4x)
            vn = v + h / 6.0 * (k1v + 2 * k2v + 2 * k3v + k4v)
            new.append((xn, vn))
        (x1, v1), (x2, v2) = new
    return x1, v1, x2, v2


def trace_rk4(k, eps, n_steps=4000):
    x1, v1, x2, v2 = monodromy_rk4(k, eps, n_steps)
    return x1 + v2


def monodromy_dop853(k, eps, rtol=1e-13, atol=1e-15):
    """Fundamental matrix at tau = 2 pi by scipy DOP853 (scalar k, eps)."""

    def rhs(t, y):
        c = k - eps * math.cos(t)
        return [y[1], c * y[0], y[3], c * y[2]]

    sol = solve_ivp(rhs, (0.0, TWO_PI), [1.0, 0.0, 0.0, 1.0],
                    method="DOP853", rtol=rtol, atol=atol)
    x1, v1, x2, v2 = sol.y[:, -1]
    return x1, v1, x2, v2


def trace_dop853(k, eps):
    x1, v1, x2, v2 = monodromy_dop853(k, eps)
    return x1 + v2


def first_crossing(k, target, trace_scalar, eps_max=1.0, d_eps=5e-4,
                   n_steps_scan=2000):
    """Smallest eps > 0 with T(k, eps) = target.

    A grid scan (vectorised RK4) brackets the first sign change of T - target
    and brentq refines it with the scalar function trace_scalar(k, eps).
    """
    grid = np.arange(0.0, eps_max + 0.5 * d_eps, d_eps)
    vals = trace_rk4(k, grid, n_steps_scan) - target
    sign = np.sign(vals)
    idx = np.nonzero(sign[:-1] * sign[1:] <= 0)[0]
    if len(idx) == 0:
        return None
    i = int(idx[0])
    lo, hi = float(grid[i]), float(grid[i + 1])
    return brentq(lambda e: trace_scalar(k, e) - target, lo, hi,
                  xtol=1e-13, rtol=1e-14)


def hill_roots(k, n_modes=60):
    """Smallest positive eps with a 2 pi-periodic (T=+2) and a 2 pi-antiperiodic
    (T=-2) solution, from the Fourier (Hill) matrix.

    x = sum_n c_n exp(i nu_n tau) gives
        (nu_n^2 + k) c_n = (eps/2) (c_{n-1} + c_{n+1}),
    with nu_n = n (periodic) or nu_n = n + 1/2 (antiperiodic).
    This is A c = eps B c with A positive definite, so eps = 1/mu for the
    eigenvalues mu of A^{-1/2} B A^{-1/2}; the smallest positive eps is
    1/mu_max.
    """
    out = []
    for shift, size in ((0.0, 2 * n_modes + 1), (0.5, 2 * n_modes)):
        nu = np.arange(size) - n_modes + shift
        a = nu ** 2 + k
        s = 1.0 / np.sqrt(a)
        b = np.zeros((size, size))
        i = np.arange(size - 1)
        b[i, i + 1] = 0.5
        b[i + 1, i] = 0.5
        m = (s[:, None] * b) * s[None, :]
        mu = np.linalg.eigvalsh(m)
        out.append(1.0 / mu[-1])
    return out[0], out[1]
