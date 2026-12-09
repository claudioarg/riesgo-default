"""Yield, duration and convexity of a bond given its future cash flows (annual compounding, ACT/365)."""
from scipy.optimize import brentq


def dirty_price(flows, y):
    return sum(cf / (1 + y) ** t for t, cf in flows)


def yield_from_price(flows, dirty):
    return brentq(lambda y: dirty_price(flows, y) - dirty, -0.5, 10.0, xtol=1e-12)


def macaulay_duration(flows, y):
    p = dirty_price(flows, y)
    return sum(t * cf / (1 + y) ** t for t, cf in flows) / p


def modified_duration(flows, y):
    return macaulay_duration(flows, y) / (1 + y)


def convexity(flows, y):
    p = dirty_price(flows, y)
    return sum(t * (t + 1) * cf / (1 + y) ** (t + 2) for t, cf in flows) / p
