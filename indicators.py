import numpy as np
import pandas as pd

def add_moving_averages(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    for w in [10, 20, 50, 200]:
        d[f"MA{w}"] = d["Close"].rolling(window=w).mean()
        d[f"MA{w}_slope"] = d[f"MA{w}"].diff(5)
    d["Vol_MA20"] = d["Volume"].rolling(window=20).mean()
    d["Vol_Ratio"] = np.where(d["Vol_MA20"] > 0, d["Volume"] / d["Vol_MA20"], 1.0)
    return d

def calculate_returns(df: pd.DataFrame) -> dict:
    close = df["Close"]
    res = {}
    for label, days in [("1D", 1), ("5D", 5), ("20D", 20), ("50D", 50)]:
        if len(close) > days and close.iloc[-1 - days] != 0:
            res[label] = (close.iloc[-1] / close.iloc[-1 - days] - 1.0) * 100.0
        else:
            res[label] = np.nan
    return res

def calculate_relative_strength(stock_df: pd.DataFrame, spy_df: pd.DataFrame) -> dict:
    if stock_df is None or spy_df is None or len(stock_df) < 55 or len(spy_df) < 55:
        return {"rs_20d": np.nan, "rs_50d": np.nan, "rs_trending_up": False}
    s_ret, m_ret = calculate_returns(stock_df), calculate_returns(spy_df)
    rs_20 = s_ret["20D"] - m_ret["20D"]
    rs_50 = s_ret["50D"] - m_ret["50D"]
    combined = pd.concat([stock_df["Close"], spy_df["Close"]], axis=1, join="inner")
    combined.columns = ["S", "M"]
    combined["RS"] = combined["S"] / combined["M"]
    rs_ma20 = combined["RS"].rolling(20).mean()
    return {
        "rs_20d": round(rs_20, 2) if pd.notna(rs_20) else np.nan,
        "rs_50d": round(rs_50, 2) if pd.notna(rs_50) else np.nan,
        "rs_trending_up": bool(combined["RS"].iloc[-1] > rs_ma20.iloc[-1]),
    }

def find_key_levels(df: pd.DataFrame, lookback: int = 60) -> dict:
    recent, recent_20 = df.tail(lookback), df.tail(20)
    curr = float(df["Close"].iloc[-1])
    high_60, low_60 = float(recent["High"].max()), float(recent["Low"].min())
    return {
        "current": round(curr, 2),
        "resistance_20d": round(float(recent_20["High"].max()), 2),
        "support_20d": round(float(recent_20["Low"].min()), 2),
        "high_60d": round(high_60, 2),
        "low_60d": round(low_60, 2),
        "dist_to_high_60d_pct": round((curr / high_60 - 1.0) * 100.0, 2) if high_60 > 0 else np.nan,
    }
