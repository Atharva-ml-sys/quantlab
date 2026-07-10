"""Inspect the raw EURUSD data to see what's actually broken."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import yfinance as yf

from quantlab.data.fetcher import _normalise

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

raw = yf.download(
    "EURUSD=X", start="2024-01-01", end="2024-02-01",
    interval="1d", auto_adjust=True, progress=False, threads=False, actions=False,
)

df = _normalise(raw)

# Find the offending rows
row_max = df[["open", "close", "low"]].max(axis=1)
bad = df[df["high"] < row_max]

print("\n=== Offending rows ===")
print(bad)

print("\n=== How big is the violation? ===")
if not bad.empty:
    diff = (row_max.loc[bad.index] - bad["high"])
    rel = diff / bad["high"]
    print(f"absolute: {diff.values}")
    print(f"relative: {rel.values}")
    print(f"\nrelative as %: {(rel * 100).values}")

print("\n=== Volume column for forex ===")
print(df["volume"].describe())