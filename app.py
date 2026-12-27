import streamlit as st
from config import DEFAULT_WATCHLIST, MARKET_INDICES
from data_fetcher import fetch_daily_data
from indicators import add_moving_averages, calculate_relative_strength, find_key_levels
from market_analysis import analyze_single_index, evaluate_market_regime
from screener import scan_watchlist
from sector_analysis import build_sector_ranking
from ui_components import plot_candlestick_with_mas, render_data_banner

st.set_page_config(page_title="J Law Trading System", page_icon="📈", layout="wide", initial_sidebar_state="collapsed")
if "watchlist" not in st.session_state:
    st.session_state.watchlist = DEFAULT_WATCHLIST.copy()

page = st.sidebar.radio("功能頁面", [
    "Dashboard 市場總覽", "Sector Ranking 板塊排行", "Stock Screener 股票掃描",
    "Stock Detail 個股詳細", "System Status 系統狀態"
])
spy_df, spy_meta = fetch_daily_data("SPY")

if page == "Dashboard 市場總覽":
    st.title("市場總覽 Dashboard")
    render_data_banner(spy_meta)
    results, vix = [], None
    for tkr, name in MARKET_INDICES.items():
        df, _ = fetch_daily_data(tkr)
        if df is not None and len(df) >= 20:
            res = analyze_single_index(tkr, name, df)
            results.append(res)
            if tkr == "^VIX":
                vix = res["close"]
    regime = evaluate_market_regime(results, vix)
    st.metric("目前市場狀態", regime["regime"], f"評分 {regime['score']}")
    st.info(regime["advice"])
    for r in regime["reasons"]:
        st.write(f"- {r}")
    cols = st.columns(len(results)) if results else []
    for col, item in zip(cols, results):
        col.metric(item["ticker"], item["close"], f"{item['chg_pct']}%")

elif page == "Sector Ranking 板塊排行":
    st.title("產業板塊強弱分析")
    render_data_banner(spy_meta)
    if spy_df is not None:
        st.dataframe(build_sector_ranking(spy_df), use_container_width=True, hide_index=True)

elif page == "Stock Screener 股票掃描":
    st.title("股票掃描器 Stock Screener")
    render_data_banner(spy_meta)
    if spy_df is not None:
        scan_df = scan_watchlist(st.session_state.watchlist, spy_df)
        st.dataframe(scan_df, use_container_width=True, hide_index=True)

elif page == "Stock Detail 個股詳細":
    st.title("個股詳細分析")
    tkr = st.text_input("輸入美股代號", value="NVDA").strip().upper()
    df, meta = fetch_daily_data(tkr)
    render_data_banner(meta)
    if df is not None and len(df) >= 20:
        d = add_moving_averages(df)
        levels = find_key_levels(df)
        rs = calculate_relative_strength(df, spy_df)
        c1, c2, c3 = st.columns(3)
        c1.metric("收盤價", levels["current"])
        c2.metric("20D 壓力", levels["resistance_20d"])
        c3.metric("RS(20日)", rs["rs_20d"])
        st.plotly_chart(plot_candlestick_with_mas(d, tkr, levels), use_container_width=True)

else:
    st.title("系統狀態")
    render_data_banner(spy_meta)
