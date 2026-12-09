"""Download and read the data: data912.com bond prices (hobby source) and the US Treasury par yield curve."""
import json
import urllib.request
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .schedules import BONDS

BASE = "https://data912.com"
TREASURY_URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
                "daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv")
TENORS = {"1 Mo": 1 / 12, "2 Mo": 2 / 12, "3 Mo": 3 / 12, "4 Mo": 4 / 12, "6 Mo": 0.5, "1 Yr": 1, "2 Yr": 2,
          "3 Yr": 3, "5 Yr": 5, "7 Yr": 7, "10 Yr": 10, "20 Yr": 20, "30 Yr": 30}


def _get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "riesgo-default"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def usd_ticker(ticker):
    return ticker + "D"  # 'D' suffix = settled in USD in Argentina (MEP)


def download(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for ticker in BONDS:
        (folder / f"hist_{usd_ticker(ticker)}.json").write_bytes(_get(f"{BASE}/historical/bonds/{usd_ticker(ticker)}"))
    (folder / "treasury_2026.csv").write_bytes(_get(TREASURY_URL.format(year=date.today().year)))


def load_history(folder, ticker):
    rows = json.loads((Path(folder) / f"hist_{usd_ticker(ticker)}.json").read_text())
    return {date.fromisoformat(r["date"]): r["c"] for r in rows}


def load_prices(folder, day=None):
    """Closing price of every bond on `day` (default: last date available for all)."""
    histories = {t: load_history(folder, t) for t in BONDS}
    if day is None:
        day = min(max(h) for h in histories.values())
    return day, {t: h[day] for t, h in histories.items() if day in h}


def load_treasury(path, day):
    """Par yields (decimals) by tenor in years on `day`: returns (tenors, yields)."""
    raw = pd.read_csv(path)
    raw["Date"] = pd.to_datetime(raw["Date"], format="%m/%d/%Y", errors="coerce")
    row = raw[raw["Date"] == pd.Timestamp(day)]
    if row.empty:
        raise ValueError(f"no Treasury curve for {day}")
    row = row.iloc[0]
    pairs = [(TENORS[c], row[c] / 100) for c in TENORS if c in row and pd.notna(row[c])]
    return np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
