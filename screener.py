import pandas as pd
from data_fetcher import fetch_daily_data
from indicators import add_moving_averages, calculate_relative_strength, calculate_returns, find_key_levels

def classify_stock(close: float, last: pd.Series, rs: dict, levels: dict) -> str:
    ma20, ma50, ma200 = last.get("MA20"), last.get("MA50"), last.get("MA200")
    rs20 = rs.get("rs_20d")
    dist_high = levels.get("dist_to_high_60d_pct", -99)
    if pd.isna(ma20) or pd.isna(ma50) or pd.isna(ma200):
        return "不符合交易條件"
    is_up = close > ma20 > ma50 > ma200
    is_down = close < ma20 < ma50 < ma200
    if is_up and rs20 is not None and rs20 > 5 and dist_high >= -6:
        return "強勢領導股"
    if is_up and dist_high >= -3:
        return "突破候選股"
    if is_up and -10 <= dist_high < -3:
        return "回檔觀察股"
    if is_down and rs20 is not None and rs20 < -5:
        return "空方候選股"
    if close < ma50:
        return "弱勢股"
    return "不符合交易條件"

def scan_watchlist(tickers: list, spy_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for tkr in tickers:
        df, meta = fetch_daily_data(tkr)
        if df is None or len(df) < 55:
            rows.append({"代號": tkr, "分類": "不符合交易條件", "收盤價": None, "錯誤": meta.get("error")})
            continue
        d = add_moving_averages(df)
        last = d.iloc[-1]
        close = float(last["Close"])
        rets = calculate_returns(df)
        rs = calculate_relative_strength(df, spy_df)
        levels = find_key_levels(df)
        rows.append({
            "代號": tkr, "分類": classify_stock(close, last, rs, levels),
            "收盤價": round(close, 2),
            "5日%": round(rets["5D"], 2) if pd.notna(rets["5D"]) else None,
            "20日%": round(rets["20D"], 2) if pd.notna(rets["20D"]) else None,
            "RS(20日)": rs["rs_20d"], "量比": round(float(last["Vol_Ratio"]), 2),
            "距60日高%": levels["dist_to_high_60d_pct"],
            "近20日壓力": levels["resistance_20d"], "近20日支撐": levels["support_20d"],
        })
    return pd.DataFrame(rows)
