import numpy as np
import pandas as pd

def _find_swing_highs_lows(df: pd.DataFrame, window: int = 5):
    highs, lows = df["High"], df["Low"]
    swing_highs, swing_lows = [], []
    for i in range(window, len(df) - window):
        h_val, l_val = float(highs.iloc[i]), float(lows.iloc[i])
        if h_val >= float(highs.iloc[i - window : i + window + 1].max()):
            swing_highs.append((df.index[i], h_val))
        if l_val <= float(lows.iloc[i - window : i + window + 1].min()):
            swing_lows.append((df.index[i], l_val))
    return swing_highs, swing_lows

def analyze_vcp(df: pd.DataFrame, lookback: int = 120) -> dict:
    if df is None or len(df) < 60:
        return {"has_vcp": False, "stage": "資料不足", "score": 0, "pivot_price": None, "contractions": [], "volume_dryup": False, "reasons": ["歷史 K 線不足 60 根"]}
    d = df.tail(lookback).copy()
    close, vol = d["Close"], d["Volume"]
    curr_price = float(close.iloc[-1])
    windows = [("T1(近60日)", 60), ("T2(近30日)", 30), ("T3(近15日)", 15)]
    contractions, ranges_pct = [], []
    for label, w in windows:
        sub = d.tail(w)
        hi, lo = float(sub["High"].max()), float(sub["Low"].min())
        rng_pct = ((hi - lo) / hi * 100.0) if hi > 0 else np.nan
        contractions.append({"window": label, "high": round(hi, 2), "low": round(lo, 2), "range_pct": round(rng_pct, 2) if pd.notna(rng_pct) else None})
        ranges_pct.append(rng_pct)
    shrinking_steps, reasons = 0, []
    if all(pd.notna(x) for x in ranges_pct):
        if ranges_pct[1] < ranges_pct[0]:
            shrinking_steps += 1
            reasons.append(f"T2 波幅 ({ranges_pct[1]:.1f}%) 小於 T1 ({ranges_pct[0]:.1f}%)")
        if ranges_pct[2] < ranges_pct[1]:
            shrinking_steps += 1
            reasons.append(f"T3 波幅 ({ranges_pct[2]:.1f}%) 小於 T2 ({ranges_pct[1]:.1f}%)")
        if ranges_pct[2] <= 12.0:
            shrinking_steps += 1
            reasons.append(f"近期收縮幅度收斂至 {ranges_pct[2]:.1f}%（≤ 12%）")
    vol_5, vol_50 = float(vol.tail(5).mean()), float(vol.tail(50).mean())
    vol_ratio = (vol_5 / vol_50) if vol_50 > 0 else 1.0
    volume_dryup = vol_ratio <= 0.85
    reasons.append(f"近 5 日均量為 50 日均量的 {vol_ratio:.2f}x" + ("（量縮整理）" if volume_dryup else "（尚未明顯量縮）"))
    pivot = float(d.tail(20)["High"].max())
    dist_to_pivot_pct = ((pivot - curr_price) / pivot * 100.0) if pivot > 0 else 99.0
    near_pivot = dist_to_pivot_pct <= 5.0
    if near_pivot:
        reasons.append(f"距近 20 日整理上緣 (${pivot:.2f}) 約 {dist_to_pivot_pct:.1f}%")
    swing_h, swing_l = _find_swing_highs_lows(d, window=4)
    score = min(shrinking_steps * 25 + (15 if volume_dryup else 0) + (10 if near_pivot else 0), 100)
    has_vcp = bool(shrinking_steps >= 2 and volume_dryup and len(swing_h) >= 1 and len(swing_l) >= 1)
    stage = "VCP 成熟待突破" if (has_vcp and near_pivot) else ("VCP 形成中" if has_vcp else ("初步收縮（未完整）" if shrinking_steps >= 1 else "無明顯 VCP"))
    return {"has_vcp": has_vcp, "stage": stage, "score": score, "pivot_price": round(pivot, 2), "dist_to_pivot_pct": round(dist_to_pivot_pct, 2), "vol_5_vs_50": round(vol_ratio, 2), "volume_dryup": volume_dryup, "contractions": contractions, "reasons": reasons}
