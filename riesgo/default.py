"""Risk-neutral default probability implied by a bond price: constant hazard rate h, recovery R.

Model (reduced form): default arrives at rate h; if it happens, the holder receives R times the
principal then outstanding (accrued interest is lost) at the default date. Price today =
  sum_i CF_i D(t_i) exp(-h t_i)  +  R * integral outstanding(s) D(s) h exp(-h s) ds.
The Treasury par curve is used as the risk-free curve, read as annually compounded zero rates (an
approximation: par yields are not zero rates).
"""

import numpy as np
from scipy.optimize import brentq

from .schedules import schedule


def make_discount(tenors, par_yields):
    """Discount factor D(t) = (1 + r(t))^-t with r linearly interpolated (flat outside the range)."""
    return lambda t: (1 + np.interp(t, tenors, par_yields)) ** -np.asarray(t, float)


def bond_inputs(ticker, settle):
    """Future flows [(t, cf)] and the principal still outstanding after each flow date."""
    flows, outstanding = [], 100.0
    steps = []  # (t, outstanding before this date's payment)
    for f in schedule(ticker):
        if f.day > settle:
            t = (f.day - settle).days / 365
            flows.append((t, f.interest + f.principal))
            steps.append((t, outstanding))
        outstanding -= f.principal
    return flows, steps


def pv(flows, steps, discount, h, recovery, cells_per_year=12):
    """Expected PV with hazard h. `steps`: (t_k, principal outstanding up to t_k)."""
    t = np.array([x for x, _ in flows])
    cf = np.array([c for _, c in flows])
    value = float(np.sum(cf * discount(t) * np.exp(-h * t)))
    start = 0.0
    for t_end, outstanding in steps:  # outstanding is constant on (start, t_end]
        n = max(1, int(np.ceil((t_end - start) * cells_per_year)))
        edges = np.linspace(start, t_end, n + 1)
        mid = (edges[:-1] + edges[1:]) / 2
        default_prob = np.exp(-h * edges[:-1]) - np.exp(-h * edges[1:])
        value += recovery * outstanding * float(np.sum(discount(mid) * default_prob))
        start = t_end
    return value


def implied_hazard(flows, steps, discount, dirty_price, recovery):
    """Constant hazard rate that reproduces the dirty price (None if no solution in [0, 10])."""
    f = lambda h: pv(flows, steps, discount, h, recovery) - dirty_price
    if f(0.0) < 0 or f(10.0) > 0:
        return None
    return brentq(f, 0.0, 10.0, xtol=1e-12)


def cumulative_pd(h, years):
    return 1 - np.exp(-h * years)


def z_spread(flows, discount, dirty_price):
    """Constant spread s (annual compounding) over the risk-free curve that reproduces the price."""
    t = np.array([x for x, _ in flows])
    cf = np.array([c for _, c in flows])
    base = discount(t)
    return brentq(lambda s: float(np.sum(cf * base / (1 + s) ** t)) - dirty_price, -0.5, 10.0, xtol=1e-12)
