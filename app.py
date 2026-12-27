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
    st.title("個股詳細與 J Law 8 階段分析")
    tkr = st.text_input("輸入美股代號", value="NVDA").strip().upper()
    df, meta = fetch_daily_data(tkr)
    render_data_banner(meta)
    if df is not None and len(df) >= 60 and spy_df is not None:
        d = add_moving_averages(df)
        levels = find_key_levels(df)
        rs = calculate_relative_strength(df, spy_df)
        engine = run_jlaw_engine(tkr, df, spy_df, market_regime)
        edges = build_multiple_edges(df)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("收盤價", levels["current"])
        c2.metric("J Law 評分", f"{engine['score']}/100")
        c3.metric("RS(20日)", rs["rs_20d"])
        c4.metric("R/R", engine["plan"]["rr_ratio"])

        st.warning(f"交易決策：{engine['action']}")

        # 一鍵開啟 Moomoo 即時看盤（無 TradingView）
        st.link_button(f"開啟 Moomoo 即時報價頁（{tkr}）", f"https://www.moomoo.com/quote/{tkr}")

        st.plotly_chart(plot_candlestick_with_mas(d, tkr, levels), use_container_width=True)

        st.subheader("進場與風控參考（日線基準）")
        p = engine["plan"]
        st.write(f"- 突破進場價：${p['breakout_entry']}｜回踩區：{p['pullback_zone']}｜停損參考：${p['stop_loss']}")
        st.write(f"- 第一目標：${p['target_1']}｜第二目標：${p['target_2']}｜{p['volume_rule']}")

        st.subheader("VCP 與基本面快照")
        vcp = engine["stages"]["6_vcp"]
        fund = engine["stages"]["5_fundamentals"]
        st.write(f"- VCP 階段：{vcp['stage']}（分數 {vcp['score']}）")
        for r in vcp["reasons"]:
            st.write(f"  - {r}")
        st.write(f"- 基本面狀態：{fund['status_note']}（營收成長：{fund['revenue_growth_pct']}%, EPS成長：{fund['earnings_growth_pct']}%, 毛利率：{fund['gross_margin_pct']}%）")

        st.subheader("Multiple Edges 支撐與壓力帶")
        st.write("支撐帶：", edges["supports"])
        st.write("壓力帶：", edges["resistances"])

else:
    st.title("系統狀態")
    render_data_banner(spy_meta)
