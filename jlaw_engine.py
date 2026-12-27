import pandas as pd
from fundamentals import fetch_fundamental_snapshot
from indicators import add_moving_averages, calculate_relative_strength
from multiple_edges import build_multiple_edges
from vcp_analysis import analyze_vcp

def run_jlaw_engine(ticker: str, stock_df: pd.DataFrame, spy_df: pd.DataFrame, market_regime: str, sector_rs_20d: float = None) -> dict:
    d = add_moving_averages(stock_df)
    last = d.iloc[-1]
    close = float(last["Close"])
    ma20, ma50, ma200 = last.get("MA20"), last.get("MA50"), last.get("MA200")
    rs = calculate_relative_strength(stock_df, spy_df)
    vcp = analyze_vcp(stock_df)
    edges = build_multiple_edges(stock_df)
    fund = fetch_fundamental_snapshot(ticker)
    market_ok = market_regime in ("強勢多頭", "偏多")
    sector_ok = sector_rs_20d is not None and sector_rs_20d >= 0
    uptrend_ok = bool(pd.notna(ma20) and pd.notna(ma50) and pd.notna(ma200) and close > ma20 > ma50 > ma200)
    leader_ok = bool((rs["rs_20d"] is not None and rs["rs_20d"] > 3.0) and rs["rs_trending_up"])
    score = min((15 if market_ok else (5 if market_regime == "盤整" else 0)) + (15 if sector_ok else 0) + (15 if leader_ok else 0) + (20 if uptrend_ok else 0) + int(vcp["score"] * 0.25) + (10 if fund["revenue_growth_pct"] is not None and fund["revenue_growth_pct"] > 0 else 0), 100)
    pivot = vcp["pivot_price"] or (edges["nearest_resistance"]["price"] if edges["nearest_resistance"] else round(close * 1.03, 2))
    stop_price = edges["nearest_support"]["price"] if edges["nearest_support"] else round(close * 0.94, 2)
    if stop_price >= pivot: stop_price = round(pivot * 0.94, 2)
    risk = max(pivot - stop_price, 0.01)
    target_1 = round(pivot + risk * 2.0, 2)
    target_2 = round(pivot + risk * 3.5, 2)
    action = "不交易（大盤強勢空頭）" if market_regime == "強勢空頭" else ("不交易（趨勢與收縮皆未成形）" if (not uptrend_ok and not vcp["has_vcp"]) else ("突破候選（等待放量站穩 Pivot）" if (market_ok and uptrend_ok and vcp["has_vcp"] and score >= 70) else "等待（條件未齊備，禁止追價）"))
    return {"ticker": ticker, "score": score, "action": action, "stages": {"5_fundamentals": fund, "6_vcp": vcp, "7_edges": edges}, "plan": {"breakout_entry": round(pivot, 2), "pullback_zone": f"${round(pivot * 0.97, 2)} - ${round(pivot * 0.99, 2)}", "stop_loss": round(stop_price, 2), "target_1": target_1, "target_2": target_2, "rr_ratio": round((target_1 - pivot) / risk, 2), "volume_rule": "突破當日量比需 ≥ 1.3x，盤中以 Moomoo 5 分鐘 K 確認 VWAP 支撐"}}
