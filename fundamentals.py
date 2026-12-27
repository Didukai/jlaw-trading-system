from datetime import datetime
import streamlit as st
import yfinance as yf

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_fundamental_snapshot(ticker: str) -> dict:
    snapshot = {"ticker": ticker, "sector": "資料不足", "industry": "資料不足", "revenue_growth_pct": None, "earnings_growth_pct": None, "gross_margin_pct": None, "next_earnings_date": "資料不足", "status_note": "部分基本面欄位缺漏，請以官方財報為準", "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    try:
        info = yf.Ticker(ticker).info or {}
        if info.get("sector"): snapshot["sector"] = info["sector"]
        if info.get("industry"): snapshot["industry"] = info["industry"]
        if isinstance(info.get("revenueGrowth"), (int, float)): snapshot["revenue_growth_pct"] = round(info["revenueGrowth"] * 100.0, 2)
        if isinstance(info.get("earningsGrowth"), (int, float)): snapshot["earnings_growth_pct"] = round(info["earningsGrowth"] * 100.0, 2)
        if isinstance(info.get("grossMargins"), (int, float)): snapshot["gross_margin_pct"] = round(info["grossMargins"] * 100.0, 2)
        cal = yf.Ticker(ticker).calendar
        if isinstance(cal, dict) and cal.get("Earnings Date") and isinstance(cal["Earnings Date"], list) and cal["Earnings Date"]:
            snapshot["next_earnings_date"] = str(cal["Earnings Date"][0])[:10]
        missing = [k for k, v in [("營收成長", snapshot["revenue_growth_pct"]), ("EPS成長", snapshot["earnings_growth_pct"]), ("毛利率", snapshot["gross_margin_pct"])] if v is None]
        snapshot["status_note"] = "基本面快照完整（延遲/估算）" if not missing else f"資料不足：缺少 {', '.join(missing)}"
    except Exception:
        snapshot["status_note"] = "資料不足：無法取得財報快照"
    return snapshot
