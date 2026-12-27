import pandas as pd
from config import SECTOR_ETFS
from data_fetcher import fetch_daily_data
from indicators import add_moving_averages, calculate_relative_strength, calculate_returns

def build_sector_ranking(spy_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for ticker, name in SECTOR_ETFS.items():
        df, _ = fetch_daily_data(ticker)
        if df is None or len(df) < 55:
            continue
        d = add_moving_averages(df)
        last = d.iloc[-1]
        rets = calculate_returns(df)
        rs = calculate_relative_strength(df, spy_df)
        ma20, ma50, ma200 = last.get("MA20"), last.get("MA50"), last.get("MA200")
        close = float(last["Close"])
        if pd.notna(ma20) and pd.notna(ma50) and pd.notna(ma200):
            align = "多頭排列" if close > ma20 > ma50 > ma200 else ("空頭排列" if close < ma20 < ma50 < ma200 else "盤整")
        else:
            align = "資料不足"
        rows.append({
            "代號": ticker, "產業": name, "收盤價": round(close, 2),
            "5日報酬%": round(rets["5D"], 2) if pd.notna(rets["5D"]) else None,
            "20日報酬%": round(rets["20D"], 2) if pd.notna(rets["20D"]) else None,
            "50日報酬%": round(rets["50D"], 2) if pd.notna(rets["50D"]) else None,
            "RS(20日)": rs["rs_20d"], "RS(50日)": rs["rs_50d"],
            "量比(20MA)": round(float(last["Vol_Ratio"]), 2), "均線排列": align,
        })
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values(by="RS(20日)", ascending=False).reset_index(drop=True)
