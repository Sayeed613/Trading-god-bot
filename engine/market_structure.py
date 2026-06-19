"""
Market Structure Engine
========================
Layer 1 of the Trading God SMC system.

Reads price action on a given timeframe (designed for 4H) and answers
one question only: is the market trending up, trending down, or ranging?

This is the trend filter. If structure says "ranging" or disagrees with
a lower-timeframe setup, the trade does not happen — no exceptions.

How it works:
1. Find raw swing highs/lows using a fractal method (local peaks/valleys)
2. Filter out insignificant swings — a move that's smaller than the
   recent average volatility (ATR) is just noise, not a real structural
   turn. This is the same principle as a ZigZag indicator's "deviation"
   setting. Without this step, every tiny wiggle gets treated as a
   meaningful swing, which makes structure flip constantly on noise.
3. Read direction from the last 2 *significant* swing highs and lows:
     - Higher high + higher low  -> uptrend
     - Lower high + lower low    -> downtrend
     - Anything else             -> ranging
"""

import pandas as pd
import numpy as np


def find_swing_points(df: pd.DataFrame, lookback: int = 2) -> pd.DataFrame:
    """
    Identify raw swing highs and swing lows using a fractal method.
    A candle at index i is a swing high if its high is the highest
    among the `lookback` candles before AND after it (mirror for lows).

    This catches every local peak/valley, including tiny noise —
    filter_significant_swings() cleans that up afterward.
    """
    df = df.copy().reset_index(drop=False)
    df['swing_high'] = False
    df['swing_low'] = False

    highs = df['high'].values
    lows = df['low'].values
    n = len(df)

    for i in range(lookback, n - lookback):
        window_high = highs[i - lookback: i + lookback + 1]
        window_low = lows[i - lookback: i + lookback + 1]

        if highs[i] == window_high.max() and np.argmax(window_high) == lookback:
            df.loc[i, 'swing_high'] = True
        if lows[i] == window_low.min() and np.argmin(window_low) == lookback:
            df.loc[i, 'swing_low'] = True

    return df.set_index(df.columns[0])


def compute_atr(df: pd.DataFrame, period: int = 14) -> float:
    """
    Average True Range — used as the noise threshold. A swing only
    counts as 'significant' if it moves at least one ATR's worth of
    price, since that's roughly the size of normal candle-to-candle
    noise on this timeframe.
    """
    high, low, close = df['high'], df['low'], df['close']
    prev_close = close.shift(1)

    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs()
    ], axis=1).max(axis=1)

    atr = tr.rolling(window=period, min_periods=1).mean()
    return float(atr.iloc[-1])


def filter_significant_swings(df_with_swings: pd.DataFrame, min_swing_size: float):
    """
    Collapse raw fractal swings down to only the ones that represent a
    genuine structural move — at least `min_swing_size` away from the
    previous confirmed swing of the opposite type. Small noise wiggles
    get dropped; consecutive same-type swings get merged into whichever
    is more extreme.

    Returns:
        (highs, lows) — each a list of (timestamp, price) tuples,
        in chronological order, significant swings only.
    """
    points = []
    for idx, row in df_with_swings.iterrows():
        if row['swing_high']:
            points.append((idx, float(row['high']), 'high'))
        if row['swing_low']:
            points.append((idx, float(row['low']), 'low'))

    if not points:
        return [], []

    filtered = [points[0]]
    for p in points[1:]:
        last = filtered[-1]
        if p[2] == last[2]:
            # Same type as the last confirmed swing — keep whichever is
            # more extreme rather than treating both as separate turns.
            if p[2] == 'high' and p[1] > last[1]:
                filtered[-1] = p
            elif p[2] == 'low' and p[1] < last[1]:
                filtered[-1] = p
            continue

        move_size = abs(p[1] - last[1])
        if move_size >= min_swing_size:
            filtered.append(p)
        # else: move too small to count as a real structural turn — drop it

    highs = [(idx, price) for idx, price, t in filtered if t == 'high']
    lows = [(idx, price) for idx, price, t in filtered if t == 'low']
    return highs, lows


def classify_structure(highs: list, lows: list, atr: float,
                        trend_window: int = 4, atr_multiplier: float = 1.5) -> str:
    """
    Classify structure using NET movement across the last `trend_window`
    significant swings — not just the last 2 points.

    Why: comparing only the last 2 swings is too local. Even a genuinely
    flat/ranging market will occasionally show the last swing slightly
    higher than the one before it, purely by noise — that's NOT a trend.
    A real trend shows clear net progress across several swings.

    The net move (last swing vs the one `trend_window` swings back) must
    exceed `atr_multiplier` x ATR to count as a real trend. Below that,
    it's structurally flat — classified as ranging.

    Returns: 'uptrend' | 'downtrend' | 'ranging'
    """
    if len(highs) < trend_window or len(lows) < trend_window:
        return 'ranging'

    recent_highs = [h[1] for h in highs[-trend_window:]]
    recent_lows = [l[1] for l in lows[-trend_window:]]

    net_high_change = recent_highs[-1] - recent_highs[0]
    net_low_change = recent_lows[-1] - recent_lows[0]
    threshold = atr * atr_multiplier

    if net_high_change > threshold and net_low_change > threshold:
        return 'uptrend'
    elif net_high_change < -threshold and net_low_change < -threshold:
        return 'downtrend'
    else:
        return 'ranging'


def get_structure_signal(df: pd.DataFrame, lookback: int = 2,
                          atr_period: int = 14, atr_multiplier: float = 1.0,
                          trend_window: int = 4, trend_atr_multiplier: float = 1.5) -> dict:
    """
    Main entry point other modules call.

    Args:
        df: raw OHLC dataframe (datetime index, columns open/high/low/close)
        lookback: fractal sensitivity for raw swing detection
        atr_period: lookback window for the noise-floor calculation
        atr_multiplier: how many ATRs a move must be to count as a real swing
                         (filters tiny wiggles out of the swing list entirely)
        trend_window: how many recent significant swings to measure net
                      movement across when deciding trend vs ranging
        trend_atr_multiplier: how many ATRs of NET movement (across
                              trend_window swings) are required to call
                              a real trend, vs ranging

    Returns:
        dict with:
            structure        -> 'uptrend' | 'downtrend' | 'ranging'
            tradeable_bias    -> 'long' | 'short' | None
            last_swing_high   -> price level of most recent significant swing high
            last_swing_low    -> price level of most recent significant swing low
    """
    df_swings = find_swing_points(df, lookback=lookback)
    atr = compute_atr(df, period=atr_period)
    min_swing_size = atr * atr_multiplier

    highs, lows = filter_significant_swings(df_swings, min_swing_size)
    structure = classify_structure(highs, lows, atr,
                                    trend_window=trend_window,
                                    atr_multiplier=trend_atr_multiplier)

    return {
        'structure': structure,
        'tradeable_bias': 'long' if structure == 'uptrend'
                           else ('short' if structure == 'downtrend' else None),
        'last_swing_high': highs[-1][1] if highs else None,
        'last_swing_low': lows[-1][1] if lows else None,
    }
