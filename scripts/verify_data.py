"""Print a quality report and render a candlestick chart from stored data."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mplfinance as mpf

from quantlab.data.quality import check_quality
from quantlab.data.reader import list_symbols, load_candles

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "notebooks"
OUTPUT_DIR.mkdir(exist_ok=True)


def plot_candles(ticker: str, df) -> Path:
    """Render an OHLCV candlestick chart and save it as a PNG."""
    chart_df = df.copy()
    chart_df = chart_df.set_index("date")
    chart_df = chart_df.rename(
        columns={
            "open": "Open", "high": "High", "low": "Low",
            "close": "Close", "volume": "Volume",
        }
    )

    out_path = OUTPUT_DIR / f"{ticker.replace('.', '_').replace('=', '_')}.png"
    mpf.plot(
        chart_df,
        type="candle",
        volume=True,
        style="nightclouds",
        title=f"{ticker} — daily candles",
        ylabel="Price",
        ylabel_lower="Volume",
        savefig=dict(fname=str(out_path), dpi=120, bbox_inches="tight"),
    )
    return out_path


def main() -> None:
    print("\n--- Registered symbols ---")
    print(list_symbols().to_string(index=False))

    for ticker in ("RELIANCE.NS", "EURUSD=X"):
        print(f"\n{'=' * 50}")
        df = load_candles(ticker)
        report = check_quality(ticker, df)
        print(report.summary())

        if not df.empty:
            path = plot_candles(ticker, df)
            print(f"  chart saved -> {path}")

    print("\n✅ Verification complete. Open the PNGs in the notebooks/ folder.\n")


if __name__ == "__main__":
    main()