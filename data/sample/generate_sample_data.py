"""
Sample Data Generator
=======================
Generates synthetic OHLC candles that behave like a trending market
(not pure random noise) so we can verify the Market Structure Engine
actually detects trends correctly before we test it on real XAUUSD data.

This is throwaway data for logic validation only. It gets replaced by
real MT5-exported history before any real backtest runs.
"""

import os
import numpy as np
import pandas as pd


def generate_trending_ohlc(n_candles: int = 300, start_price: float = 2300.0,
                            seed: int = 42) -> pd.DataFrame:
    """
    Builds a synthetic price series with three distinct phases:
    uptrend -> ranging -> downtrend, so we can confirm the structure
    engine correctly identifies each phase.

    Phase 2 (ranging) uses a mean-reverting oscillation rather than a
    plain random walk — a true random walk wanders even with zero
    drift, which doesn't represent a real sideways/consolidating market.
    Real ranging price bounces between actual support and resistance.
    """
    rng = np.random.default_rng(seed)
    phase_len = n_candles // 3
    remainder = n_candles - 2 * phase_len

    # Phase 1 — uptrend: steady upward drift + noise
    drift1 = np.full(phase_len, 0.6)
    noise1 = rng.normal(0, 2.0, phase_len)
    closes1 = start_price + np.cumsum(drift1 + noise1)

    # Phase 2 — ranging: mean-reverting oscillation around a fixed level,
    # bounded so it can't drift away like phase 1 or 3.
    range_center = closes1[-1]
    t = np.arange(phase_len)
    oscillation = 8 * np.sin(2 * np.pi * t / 20)  # bounded swing, ~20-candle cycle
    mean_revert_noise = rng.normal(0, 1.0, phase_len)
    closes2 = range_center + oscillation + mean_revert_noise

    # Phase 3 — downtrend: steady downward drift + noise, starting from
    # wherever phase 2 ended
    drift3 = np.full(remainder, -0.6)
    noise3 = rng.normal(0, 2.0, remainder)
    closes3 = closes2[-1] + np.cumsum(drift3 + noise3)

    closes = np.concatenate([closes1, closes2, closes3])

    opens = np.roll(closes, 1)
    opens[0] = start_price

    highs = np.maximum(opens, closes) + rng.uniform(0.5, 3.0, size=n_candles)
    lows = np.minimum(opens, closes) - rng.uniform(0.5, 3.0, size=n_candles)

    dates = pd.date_range(start="2024-01-01", periods=n_candles, freq="4h")

    df = pd.DataFrame({
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
    }, index=dates)
    df.index.name = "datetime"

    return df


if __name__ == "__main__":
    df = generate_trending_ohlc()
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out_path = os.path.join(project_root, "data", "sample", "xauusd_4h_sample.csv")
    df.to_csv(out_path)
    print(f"Sample data saved: {out_path}")
    print(df.head())
    print("...")
    print(df.tail())
