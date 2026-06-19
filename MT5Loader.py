"""
MT5 Data Loader
=================
Converts MT5-exported history CSV files into the clean OHLC format every
engine module expects: datetime index, lowercase open/high/low/close columns.

MT5 exports are TAB-separated (not comma) with this column layout:
    <DATE>    <TIME>    <OPEN>    <HIGH>    <LOW>    <CLOSE>    <TICKVOL>    <VOL>    <SPREAD>

Example row:
    2017.06.01    00:00:00    1268.67    1269.41    1266.94    1267.16    4488    2344726    24
"""

import pandas as pd


def load_mt5_history(filepath: str) -> pd.DataFrame:
    """
    Load an MT5-exported CSV and return a clean OHLC dataframe ready for
    every other module in this engine to consume directly.

    Args:
        filepath: path to the MT5-exported .csv file

    Returns:
        DataFrame with datetime index, columns: open, high, low, close
        Sorted oldest -> newest (verified, not assumed).
    """
    df = pd.read_csv(filepath, sep='\t')

    # MT5 wraps headers like <DATE> <OPEN> etc — strip the angle brackets
    # and lowercase everything so column names are predictable downstream
    df.columns = [c.strip('<>').lower() for c in df.columns]

    required = {'date', 'time', 'open', 'high', 'low', 'close'}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"MT5 file is missing expected columns: {missing}. "
            f"Found columns: {list(df.columns)}"
        )

    df['datetime'] = pd.to_datetime(
        df['date'] + ' ' + df['time'], format='%Y.%m.%d %H:%M:%S'
    )
    df = df.set_index('datetime')
    df = df[['open', 'high', 'low', 'close']].astype(float)

    # Don't assume MT5 exports oldest-first — verify and fix if needed.
    # Every module downstream depends on chronological order being correct.
    df = df.sort_index()

    return df


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python3 mt5_loader.py <path_to_mt5_export.csv>")
        sys.exit(1)

    df = load_mt5_history(sys.argv[1])
    print(f"Loaded {len(df)} candles")
    print(f"Date range: {df.index[0]} to {df.index[-1]}")
    print(df.head())