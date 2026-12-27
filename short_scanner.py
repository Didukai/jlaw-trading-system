import numpy as np
import pandas as pd
from data_fetcher import fetch_daily_data
from indicators import add_moving_averages, calculate_relative_strength, calculate_returns

def classify_short_setup(df: pd.DataFrame, rs_20d: float) -> dict:
    if df is None or len(df) < 60:
        return {"setup": "資料不足", "tradable": False, "score": 0, "reasons": ["K 線不足"]}
    d = add_moving_averages(df)
    last, prev = d.iloc[-1], d.iloc[-2]
    close = float(last["Close"])
    ma20, ma50, ma200 = last.get("MA20"), last.get("MA50"), last.get("MA200")
    vol_ratio = float(last["Vol_Ratio"])
    sup_20 = float(d.tail(21).iloc[:-1]["Low"].min())
    res_20 = float(d.tail(21).iloc[:-1]["High"].max())
    high_10 = float(d.tail(10)["High"].max())
    prev_high_20 = float(d.tail(30).head(20)["High"].max())
    reasons, score = [], 0
    below_mas = pd.notna(ma20) and pd.notna(ma50) and close < ma20 and close < ma50
    bear_stack = below_mas and pd.notna(ma200) and close < ma20 < ma50 < ma200
    if bear_stack:
        score += 30
        reasons.append("均線空頭排列")
    elif below_mas:
        score += 15
        reasons.append("股價位於 20MA 與 50MA 之下")
    if rs_20d is not None and not np.isnan(rs_20d) and rs_20d < -5:
        score += 20
        reasons.append(f"RS 20日 {rs_20d:.2f}%")
    setup, tradable = "一般弱勢（非空方訊號）", False
    stop_ref = round(max(res_20, float(ma20) if pd.notna(ma20) else res_20) * 1.01, 2)
    if close < sup_20 and vol_ratio >= 1.2:
        setup, tradable, score = "Breakdown（放量跌破支撐）", True, score + 30
        stop_ref = round(sup_20 * 1.015, 2)
    elif float(prev["High"]) >= res_20 * 0.995 and close < res_20 * 0.97:
        setup, tradable, score = "Failed Breakout（假突破轉弱）", True, score + 25
        stop_ref = round(float(prev["High"]) * 1.01, 2)
    elif below_mas and high_10 < prev_high_20 * 0.97 and close < float(prev["Low"]):
        setup, tradable, score = "Lower High（高點降低轉弱）", True, score + 20
        stop_ref = round(float(prev["Low"]) * 1.02, 2)
    elif bear_stack and close > float(d.tail(5)["Low"].min()) and close < float(ma20):
        setup, score = "Bear Flag / 弱勢回抽", score + 15
        tradable = score >= 65
    target_1 = round(close * 0.94, 2)
    rr = round((close - target_1) / max(stop_ref - close, 0.01), 2)
    return {"setup": setup, "tradable": tradable, "score": min(score, 100), "entry_ref": round(close, 2), "stop_ref": stop_ref, "target_1": target_1, "rr_ratio": rr, "reasons": reasons or ["未達空方交易門檻"]}

def scan_shorts(tickers: list, spy_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for tkr in tickers:
        df, _ = fetch_daily_data(tkr)
        if df is None or len(df) < 60: continue
        rets = calculate_returns(df)
        rs = calculate_relative_strength(df, spy_df)
        info = classify_short_setup(df, rs["rs_20d"])
        rows.append({"代號": tkr, "可交易空方": "是" if info["tradable"] else "否", "空方型態": info["setup"], "評分": info["score"], "現價": info["entry_ref"], "停損參考": info["stop_ref"], "目標1": info["target_1"], "R/R": info["rr_ratio"], "RS(20日)": rs["rs_20d"], "20日%": round(rets["20D"], 2) if pd.notna(rets["20D"]) else None})
    return pd.DataFrame(rows).sort_values(by=["可交易空方", "評分"], ascending=[False, False]).reset_index(drop=True) if rows else pd.DataFrame()
