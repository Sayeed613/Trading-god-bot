"""
Test: Market Structure Engine
================================
Runs the structure engine across the synthetic dataset in rolling
windows, to confirm it correctly identifies:
  - the uptrend phase (first third of the data)
  - the ranging phase (middle third)
  - the downtrend phase (last third)

If this doesn't classify correctly, nothing downstream (order blocks,
liquidity sweeps) can be trusted, since they all depend on structure
being right first.
"""

import sys, os
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

import pandas as pd
from engine.market_structure import get_structure_signal

csv_path = os.path.join(project_root, "data", "sample", "xauusd_4h_sample.csv")
df = pd.read_csv(csv_path, index_col="datetime", parse_dates=True)

n = len(df)
phase_len = n // 3

phases = {
    "Phase 1 (should be UPTREND)": df.iloc[:phase_len],
    "Phase 2 (should be RANGING)": df.iloc[phase_len:2 * phase_len],
    "Phase 3 (should be DOWNTREND)": df.iloc[2 * phase_len:],
}

print("=" * 60)
print("MARKET STRUCTURE ENGINE — VALIDATION TEST")
print("=" * 60)

for label, chunk in phases.items():
    signal = get_structure_signal(chunk, lookback=2)
    print(f"\n{label}")
    print(f"  Candles analyzed   : {len(chunk)}")
    print(f"  Detected structure : {signal['structure'].upper()}")
    print(f"  Tradeable bias     : {signal['tradeable_bias']}")
    print(f"  Last swing high    : {signal['last_swing_high']}")
    print(f"  Last swing low     : {signal['last_swing_low']}")

print("\n" + "=" * 60)
print("Rolling check — structure as it would update candle by candle")
print("=" * 60)

# Simulate how the bot sees structure evolving in real time —
# only using data UP TO each point, never peeking forward.
checkpoints = [50, 100, 150, 200, 250, n - 1]
for cp in checkpoints:
    window = df.iloc[max(0, cp - 60):cp + 1]  # last 60 candles, like the bot would see live
    signal = get_structure_signal(window, lookback=2)
    print(f"  At candle {cp:>4} ({df.index[cp]}): structure = {signal['structure'].upper()}")
