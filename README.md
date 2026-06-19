# Trading God — XAUUSD SMC Bot

A Smart Money Concepts (SMC) trading bot for XAUUSD (Gold), built in modular layers. Currently at **Module 1 of 3** — the Market Structure Engine.

---

## Overview

This bot analyzes XAUUSD price action using institutional trading concepts (Smart Money):
- **Module 1** → Trend filter: uptrend, downtrend, or ranging ✅
- **Module 2** → Order Block detection (last opposing candle before a strong move) — *planned*
- **Module 3** → Liquidity Sweep detection (entry trigger) — *planned*

No trade is executed unless all three modules agree.

---

## Module 1: Market Structure Engine

`engine/market_structure.py`

Reads price action on any timeframe and classifies the market as `uptrend`, `downtrend`, or `ranging`. This is the top-level filter — if structure says "ranging", no trade happens.

### How it works

1. **Finds raw swing highs/lows** using a fractal method (local peaks/valleys)
2. **Filters out noise** using ATR (Average True Range) as the minimum swing size — only moves larger than the noise floor count as structural turns
3. **Classifies the trend** using net movement across the last 4 significant swings (not just 2), which avoids false signals from normal market noise

### Key function

```python
from engine.market_structure import get_structure_signal

result = get_structure_signal(df)
# Returns: {'structure': 'uptrend', 'tradeable_bias': 'long', 
#           'last_swing_high': 2356.2, 'last_swing_low': 2331.8}
```

### Validation

Tested against synthetic data with 3 deliberate phases (uptrend → ranging → downtrend). All 3 phases are correctly identified. Also validated against real 7-year XAUUSD history (2017–2026) on H1, H4, and M15 timeframes.

---

## Real XAUUSD Results (2017–2026)

| Timeframe | Candles | Structure | Bias |
|-----------|---------|-----------|------|
| H4 | 13,978 | ranging | None |
| H1 | 53,330 | downtrend | short |
| M15 | 100,000 | ranging | None |

---

## Project Structure

```
trading-god-bot/
├── engine/
│   └── market_structure.py     ← Module 1 — trend filter
├── data/
│   ├── sample/                 ← Sample data generator
│   ├── XAUUSD_H1_*.csv         ← Real 1-hour data
│   ├── XAUUSD_H4_*.csv         ← Real 4-hour data
│   └── XAUUSD_M15_*.csv        ← Real 15-minute data
├── tests/
│   └── test_market_structure.py
├── MT5Loader.py                ← Converts MT5 exports to clean OHLC
├── backtest/                   ← Will house the backtester
├── config/                     ← Risk params, account settings
└── requirements.txt
```

---

## Requirements

- Python 3.10+
- pandas
- numpy

```bash
pip install pandas numpy
```

---

## Usage

### Load MT5 data and run the engine

```python
from MT5Loader import load_mt5_history
from engine.market_structure import get_structure_signal

df = load_mt5_history("data/XAUUSD_H4_201706010000_202606192000.csv")
signal = get_structure_signal(df)
print(signal)
```

### Run tests

```bash
python tests/test_market_structure.py
```

### Generate sample data

```bash
python data/sample/generate_sample_data.py
```

---

## Data

The real XAUUSD CSV files were exported from MetaTrader 5. They use a tab-separated MT5 format with columns: `<DATE>  <TIME>  <OPEN>  <HIGH>  <LOW>  <CLOSE>  <TICKVOL>  <VOL>  <SPREAD>`. The `MT5Loader.py` module handles parsing automatically.

---

## Roadmap

- [x] **Module 1** — Market Structure Engine
- [ ] **Module 2** — Order Block Detector (1H)
- [ ] **Module 3** — Liquidity Sweep Detector (15M)
- [ ] **Backtester** — Trade on all 3 modules together
- [ ] **Config** — Risk parameters and account settings

---

## License

MIT
