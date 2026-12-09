"""Rebuild the tables and figure.  Usage: python run.py [--download]"""
import sys
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from riesgo import analytics
from riesgo.data import download, load_history, load_prices, load_treasury
from riesgo.default import bond_inputs, cumulative_pd, implied_hazard, make_discount, z_spread
from riesgo.schedules import BONDS, future_flows, residual_and_accrued

ROOT = Path(__file__).parent
DATA, RESULTS = ROOT / "data", ROOT / "results"
RECOVERIES = (0.0, 0.25, 0.40, 0.55)
PAIRS = [("GD29", "AL29"), ("GD30", "AL30"), ("GD35", "AL35"), ("GD38", "AE38"), ("GD41", "AL41")]
HORIZON = 5.0


def main():
    if "--download" in sys.argv or not list(DATA.glob("hist_*.json")):
        download(DATA)
    RESULTS.mkdir(exist_ok=True)
    day, prices = load_prices(DATA)
    discount = make_discount(*load_treasury(DATA / "treasury_2026.csv", day))

    rows = []
    for ticker, price in prices.items():
        _, accrued = residual_and_accrued(ticker, day)
        flows, steps = bond_inputs(ticker, day)
        dirty = price + accrued
        row = {"bond": ticker, "law": BONDS[ticker][1], "price": price,
               "yield_pct": 100 * analytics.yield_from_price(future_flows(ticker, day), dirty),
               "z_spread_pct": 100 * z_spread(flows, discount, dirty)}
        for r in RECOVERIES:
            h = implied_hazard(flows, steps, discount, dirty, r)
            row[f"hazard_R{int(r * 100)}_pct"] = None if h is None else 100 * h
            row[f"pd5y_R{int(r * 100)}_pct"] = None if h is None else 100 * cumulative_pd(h, HORIZON)
        rows.append(row)
    table = pd.DataFrame(rows).sort_values("bond").reset_index(drop=True)
    table.to_csv(RESULTS / "implied_default.csv", index=False, float_format="%.3f")

    pairs = []
    for ny, local in PAIRS:
        a, b = table.set_index("bond").loc[ny], table.set_index("bond").loc[local]
        pairs.append({"maturity": ny[2:], "ny": ny, "local": local, "price_ny": a.price, "price_local": b.price,
                      "yield_gap_bp": 100 * (b.yield_pct - a.yield_pct),
                      "hazard_gap_R40_pp": b.hazard_R40_pct - a.hazard_R40_pct,
                      "pd5y_ny_R40_pct": a.pd5y_R40_pct, "pd5y_local_R40_pct": b.pd5y_R40_pct})
    pairs = pd.DataFrame(pairs)
    pairs.to_csv(RESULTS / "law_gap.csv", index=False, float_format="%.3f")

    # Daily yield gap (local minus NY) of each pair, same cash flows on both sides.
    series = {}
    for ny, local in PAIRS:
        hn, hl = load_history(DATA, ny), load_history(DATA, local)
        gaps = {}
        for d in sorted(set(hn) & set(hl)):
            try:
                ys = [analytics.yield_from_price(future_flows(t, d), (p[t][d]) + residual_and_accrued(t, d)[1])
                      for t, p in ((ny, {ny: hn}), (local, {local: hl}))]
            except ValueError:
                continue
            gaps[d] = 1e4 * (ys[1] - ys[0])
        series[ny[2:]] = pd.Series(gaps)
    gap_history = pd.DataFrame(series)
    gap_history.index = pd.to_datetime(gap_history.index)
    gap_history.to_csv(RESULTS / "yield_gap_history.csv", index_label="date", float_format="%.1f")
    summary = pd.DataFrame({"first": gap_history.apply(lambda s: s.dropna().index.min().date()),
                            "median_all_bp": gap_history.median(), "median_last_250_bp": gap_history.tail(250).median(),
                            "latest_bp": gap_history.apply(lambda s: s.dropna().iloc[-1]),
                            "share_days_local_higher": (gap_history > 0).sum() / gap_history.notna().sum()})
    summary.to_csv(RESULTS / "yield_gap_summary.csv", float_format="%.3f")

    fig, ax = plt.subplots(figsize=(8, 4))
    for col in ("30", "35"):
        ax.plot(gap_history.index, gap_history[col], lw=0.8, label=f"20{col}: local minus NY law")
    ax.axhline(0, color="black", lw=0.5)
    ax.set(ylabel="Yield gap (bp)", title="Local-law yield minus New York-law yield, same cash flows")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(RESULTS / "law_gap_history.png", dpi=150)

    print(f"Prices of {day}")
    print(table.round(2).to_string(index=False))
    print(pairs.round(2).to_string(index=False))
    print(summary.round(2).to_string())


if __name__ == "__main__":
    main()
