"""
20美元以下高波動個股掃描器（Sub-$20 High-Volatility Scanner）
結合流動性過濾、ATR%波動度、量比動能與 VCP/均線結構，給出明確進場決策與風控價位。
"""
import numpy as np
import pandas as pd
from data_fetcher import fetch_daily_data
from indicators import add_moving_averages, calculate_relative_strength
from vcp_analysis import analyze_vcp

# 預設常見 $20 以下高波動美股觀察池（涵蓋 AI應用、太空/無人機、能源/核能、加密/金融科技、生技）
DEFAULT_SUB20_WATCHLIST = [
    "SOUN", "BBAI", "RKLB", "LUNR", "ASTS", "ACHR", "JOBY",
    "SMR", "OKLO", "PLUG", "FCEL", "RIOT", "MARA", "CLSK",
    "CIFR", "WULF", "SOFI", "UPST", "LCID", "NIO", "XPEV",
    "GRAB", "SNAP", "PINS", "OPEN", "ENVX", "QS", "IONQ",
    "RGTI", "QBTS", "SERV", "KULR", "ONDS"
]


def _calc_atr_pct(df: pd.DataFrame, period: int = 14) -> float:
    high = df["High"]
    low = df["Low"]
    prev_close = df["Close"].shift(1)
    tr = pd.concat([
        (high - low),
        (high - prev_close).abs(),
        (low - prev_close).abs(),
    ], axis=1).max(axis=1)
    atr = float(tr.tail(period).mean())
    curr = float(df["Close"].iloc[-1])
    return round((atr / curr * 100.0), 2) if curr > 0 else 0.0


def analyze_sub20_stock(ticker: str, df: pd.DataFrame, spy_df: pd.DataFrame, market_regime: str) -> dict:
    if df is None or len(df) < 60:
        return None

    d = add_moving_averages(df)
    last = d.iloc[-1]
    prev = d.iloc[-2]
    close = float(last["Close"])

    # 1. 價格區間過濾（嚴格 $2 ~ $20）
    if close > 20.0 or close < 2.0:
        return None

    # 2. 流動性過濾（近 20 日均量）
    avg_vol_20 = float(d["Volume"].tail(20).mean())
    vol_ratio = float(last["Vol_Ratio"])
    atr_pct = _calc_atr_pct(d, 14)

    ma10 = last.get("MA10")
    ma20 = last.get("MA20")
    ma50 = last.get("MA50")

    rs = calculate_relative_strength(df, spy_df)
    vcp = analyze_vcp(df)

    pivot = vcp["pivot_price"] if vcp["pivot_price"] else float(d.tail(20)["High"].max())
    dist_to_pivot = ((pivot - close) / pivot * 100.0) if pivot > 0 else 99.0

    # 評分與進場條件檢核
    score = 0
    reasons = []

    liquid_ok = avg_vol_20 >= 500_000
    if liquid_ok:
        score += 15
    else:
        reasons.append(f"均量僅 {int(avg_vol_20/1000)}K（低於 500K，流動性偏低）")

    high_vol_ok = atr_pct >= 4.0
    if high_vol_ok:
        score += 20
        reasons.append(f"ATR波動率 {atr_pct}%（具備短線價差空間）")
    else:
        reasons.append(f"ATR波動率 {atr_pct}%（波動偏溫和）")

    trend_ok = bool(pd.notna(ma10) and pd.notna(ma20) and pd.notna(ma50) and close > ma20 and ma20 > ma50)
    if trend_ok:
        score += 25
        reasons.append("站穩 20MA 且 20MA > 50MA（短中期多頭）")
    elif pd.notna(ma20) and close > ma20:
        score += 10
        reasons.append("站上 20MA（剛轉強）")

    momentum_ok = vol_ratio >= 1.2 or (rs["rs_20d"] is not None and rs["rs_20d"] > 5.0)
    if vol_ratio >= 1.3:
        score += 20
        reasons.append(f"量比放大至 {vol_ratio:.2f}x")
    elif rs["rs_20d"] is not None and rs["rs_20d"] > 5.0:
        score += 15
        reasons.append(f"20日相對強度 RS +{rs['rs_20d']:.1f}%")

    if vcp["has_vcp"] or dist_to_pivot <= 4.0:
        score += 20
        reasons.append(f"接近整理上緣 Pivot ${pivot:.2f}（距 {dist_to_pivot:.1f}%）")

    score = min(score, 100)

    # 停損與目標計算（低價股波動大，停損抓 1.0 倍 ATR 或近 5 日低點取較嚴格者）
    low_5 = float(d.tail(5)["Low"].min())
    atr_dollar = close * (atr_pct / 100.0)
    stop_loss = round(max(low_5 * 0.99, close - atr_dollar * 1.2), 2)
    if stop_loss >= close:
        stop_loss = round(close * 0.93, 2)

    risk = max(close - stop_loss, 0.01)
    target_1 = round(close + risk * 2.0, 2)
    rr_ratio = round((target_1 - close) / risk, 2)

    # 進場決策輸出
    if not liquid_ok:
        decision = "不交易（流動性不足）"
    elif market_regime == "強勢空頭":
        decision = "不交易（大盤強勢空頭）"
    elif trend_ok and high_vol_ok and (dist_to_pivot <= 4.0 or vol_ratio >= 1.3) and score >= 70:
        decision = "✅ 可進場觀察（突破/動能達標）"
    elif trend_ok and score >= 55:
        decision = "⏳ 觀察等待（等放量或靠近 Pivot）"
    else:
        decision = "❌ 觀望（趨勢或波動未達標）"

    chg_pct = round(((close - float(prev["Close"])) / float(prev["Close"])) * 100.0, 2)

    return {
        "代號": ticker,
        "進場決策": decision,
        "評分": score,
        "現價($)": round(close, 2),
        "漲跌%": chg_pct,
        "ATR波動%": atr_pct,
        "量比": round(vol_ratio, 2),
        "20日均量(萬)": round(avg_vol_20 / 10000.0, 1),
        "Pivot突破價": round(pivot, 2),
        "停損參考": stop_loss,
        "目標價(2R)": target_1,
        "R/R": rr_ratio,
        "判斷依據": "；".join(reasons[:3]),
    }


def scan_sub20_stocks(tickers: list, spy_df: pd.DataFrame, market_regime: str) -> pd.DataFrame:
    rows = []
    seen = set()
    for tkr in tickers:
        t = tkr.strip().upper()
        if not t or t in seen:
            continue
        seen.add(t)
        df, _ = fetch_daily_data(t)
        res = analyze_sub20_stock(t, df, spy_df, market_regime)
        if res:
            rows.append(res)
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values(by=["評分", "ATR波動%"], ascending=[False, False]).reset_index(drop=True)
