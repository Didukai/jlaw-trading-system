import pandas as pd
from indicators import add_moving_averages

def analyze_single_index(ticker: str, name: str, df: pd.DataFrame) -> dict:
    d = add_moving_averages(df)
    last = d.iloc[-1]
    prev = d.iloc[-2] if len(d) >= 2 else last
    close = float(last["Close"])
    chg_pct = (close / float(prev["Close"]) - 1.0) * 100.0
    pos = {}
    for w in [10, 20, 50, 200]:
        val = last.get(f"MA{w}")
        pos[f"MA{w}"] = ("站上" if close > val else "跌破") if pd.notna(val) and val > 0 else "資料不足"
    ma20, ma50, ma200 = last.get("MA20"), last.get("MA50"), last.get("MA200")
    if pd.notna(ma20) and pd.notna(ma50) and pd.notna(ma200):
        alignment = "多頭排列" if close > ma20 > ma50 > ma200 else ("空頭排列" if close < ma20 < ma50 < ma200 else "均線糾結/盤整")
    else:
        alignment = "資料不足"
    return {
        "ticker": ticker, "name": name, "close": round(close, 2),
        "chg_pct": round(chg_pct, 2), "vol_ratio": round(float(last["Vol_Ratio"]), 2),
        "alignment": alignment, "pos": pos,
    }

def evaluate_market_regime(index_results: list, vix_close: float = None) -> dict:
    reasons, score, high_vol = [], 0, False
    for item in index_results:
        if item["ticker"] == "^VIX":
            continue
        tkr, p = item["ticker"], item["pos"]
        if item["alignment"] == "多頭排列":
            score += 2
            reasons.append(f"{tkr} 多頭排列（{item['close']} > 20MA > 50MA > 200MA）")
        elif item["alignment"] == "空頭排列":
            score -= 2
            reasons.append(f"{tkr} 空頭排列（{item['close']} < 20MA < 50MA < 200MA）")
        elif p["MA20"] == "站上" and p["MA50"] == "站上":
            score += 1
            reasons.append(f"{tkr} 站上 20/50MA，結構偏多")
        elif p["MA20"] == "跌破" and p["MA50"] == "跌破":
            score -= 1
            reasons.append(f"{tkr} 跌破 20/50MA，短中期轉弱")
        else:
            reasons.append(f"{tkr} 均線糾結，盤整過渡")
    if vix_close is not None:
        if vix_close >= 25:
            high_vol = True
            score -= 1
            reasons.append(f"VIX {vix_close:.2f}（≥ 25），波動劇烈")
        elif vix_close >= 20:
            reasons.append(f"VIX {vix_close:.2f}（20~25），波動略偏高")
        else:
            reasons.append(f"VIX {vix_close:.2f}（< 20），波動穩定")
    if score >= 6 and not high_vol:
        regime, advice = "強勢多頭", "尋找產業領導股的 VCP 收縮與突破多方機會。"
    elif score >= 2:
        regime, advice = "偏多", "優先尋找多方機會，嚴格挑 RS 領先者。"
    elif score > -2:
        regime, advice = "盤整", "降低交易頻率，等待明確突破。"
    elif score > -6:
        regime, advice = "偏空", "減少多方曝險，觀察弱勢股與空方機會。"
    else:
        regime, advice = "強勢空頭", "保護本金優先，避免勉強抄底做多。"
    if high_vol:
        advice = f"【劇烈波動警示】{advice}"
    return {"regime": regime, "advice": advice, "reasons": reasons, "score": score}
