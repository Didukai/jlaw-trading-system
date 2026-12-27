import numpy as np
import pandas as pd
from indicators import add_moving_averages

def _cluster_levels(prices: list, tolerance_pct: float = 1.8):
    clean = sorted([float(p) for p in prices if p is not None and np.isfinite(p) and p > 0])
    if not clean:
        return []
    clusters = []
    for p in clean:
        placed = False
        for c in clusters:
            center = np.mean(c["prices"])
            if abs(p - center) / center * 100.0 <= tolerance_pct:
                c["prices"].append(p)
                placed = True
                break
        if not placed:
            clusters.append({"prices": [p]})
    return [{"price": round(float(np.mean(c["prices"])), 2), "low": round(float(min(c["prices"])), 2), "high": round(float(max(c["prices"])), 2), "touches": len(c["prices"])} for c in clusters]

def build_multiple_edges(df: pd.DataFrame) -> dict:
    d = add_moving_averages(df)
    last = d.iloc[-1]
    curr = float(last["Close"])
    candidates = [float(last[f"MA{w}"]) for w in [10, 20, 50, 200] if pd.notna(last.get(f"MA{w}"))]
    for lookback in [20, 60, 120]:
        sub = d.tail(lookback)
        candidates.extend([float(sub["High"].max()), float(sub["Low"].min())])
    candidates.extend([float(x) for x in d.tail(60)["Close"].quantile([0.2, 0.4, 0.6, 0.8]).tolist()])
    zones = _cluster_levels(candidates, tolerance_pct=2.0)
    supports = sorted([z for z in zones if z["price"] <= curr], key=lambda x: x["price"], reverse=True)
    resistances = sorted([z for z in zones if z["price"] > curr], key=lambda x: x["price"])
    ma_edges = {f"MA{w}": (round(float(last[f"MA{w}"]), 2) if pd.notna(last.get(f"MA{w}")) else None) for w in [10, 20, 50, 200]}
    return {"current_price": round(curr, 2), "ma_edges": ma_edges, "supports": supports[:3], "resistances": resistances[:3], "nearest_support": supports[0] if supports else None, "nearest_resistance": resistances[0] if resistances else None}
