import streamlit as st
from config import DEFAULT_WATCHLIST, MARKET_INDICES
from data_fetcher import fetch_daily_data
from indicators import add_moving_averages, calculate_relative_strength, find_key_levels
from jlaw_engine import run_jlaw_engine
from market_analysis import analyze_single_index, evaluate_market_regime
from multiple_edges import build_multiple_edges
from screener import scan_watchlist
from sector_analysis import build_sector_ranking
from short_scanner import scan_shorts
from sub20_scanner import DEFAULT_SUB20_WATCHLIST, scan_sub20_stocks
from ui_components import plot_candlestick_with_mas, render_data_banner
from vcp_analysis import analyze_vcp

st.set_page_config(page_title="J Law Trading System", page_icon="📈", layout="wide", initial_sidebar_state="collapsed")
if "watchlist" not in st.session_state:
    st.session_state.watchlist = DEFAULT_WATCHLIST.copy()
if "sub20_watchlist" not in st.session_state:
    st.session_state.sub20_watchlist = DEFAULT_SUB20_WATCHLIST.copy()

page = st.sidebar.radio("功能頁面", [
    "Dashboard 市場總覽",
    "Sector Ranking 板塊排行",
    "Stock Screener 股票掃描",
    "Sub-$20 低價高波動掃描",
    "VCP Scanner 收縮掃描",
    "Short Scanner 空方掃描",
    "Stock Detail 個股詳細",
    "System Status 系統狀態",
])
spy_df, spy_meta = fetch_daily_data("SPY")

# 先算大盤狀態供引擎使用
market_regime = "盤整"
market_results, vix = [], None
for tkr, name in MARKET_INDICES.items():
    df, _ = fetch_daily_data(tkr)
    if df is not None and len(df) >= 20:
        res = analyze_single_index(tkr, name, df)
        market_results.append(res)
        if tkr == "^VIX":
            vix = res["close"]
regime_info = evaluate_market_regime(market_results, vix)
market_regime = regime_info["regime"]

if page == "Dashboard 市場總覽":
    st.title("市場總覽 Dashboard")
    render_data_banner(spy_meta)
    st.metric("目前市場狀態", market_regime, f"評分 {regime_info['score']}")
    st.info(regime_info["advice"])
    for r in regime_info["reasons"]:
        st.write(f"- {r}")
    cols = st.columns(len(market_results)) if market_results else []
    for col, item in zip(cols, market_results):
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
        st.dataframe(scan_watchlist(st.session_state.watchlist, spy_df), use_container_width=True, hide_index=True)

elif page == "Sub-$20 低價高波動掃描":
    st.title("20 美元以下高波動個股掃描器（$2 ~ $20）")
    render_data_banner(spy_meta)
    st.caption("篩選條件：收盤價 $2~$20、20日均量 ≥ 50萬股、ATR波動率 ≥ 4%、站穩 20MA 且接近 Pivot 或放量。篩出後請點「Stock Detail」開 Moomoo 確認 5 分鐘 K 與 VWAP。")

    extra_tkrs = st.text_input("額外加入掃描代號（逗號分隔，例如：APLD, WOLF, HIMS）", value="")
    scan_list = st.session_state.sub20_watchlist.copy()
    if extra_tkrs.strip():
        scan_list.extend([x.strip().upper() for x in extra_tkrs.split(",") if x.strip()])

    if spy_df is not None:
        sub20_df = scan_sub20_stocks(scan_list, spy_df, market_regime)
        if not sub20_df.empty:
            st.dataframe(sub20_df, use_container_width=True, hide_index=True)
        else:
            st.info("目前掃描池中沒有符合 $2 ~ $20 價格區間且資料完整的標的。")

elif page == "VCP Scanner 收縮掃描":
    st.title("VCP 波動收縮掃描")
    render_data_banner(spy_meta)
    rows = []
    for tkr in st.session_state.watchlist:
        df, _ = fetch_daily_data(tkr)
        if df is not None and len(df) >= 60:
            v = analyze_vcp(df)
            rows.append({
                "代號": tkr,
                "型態階段": v["stage"],
                "VCP分數": v["score"],
                "Pivot突破價": v["pivot_price"],
                "距Pivot%": v["dist_to_pivot_pct"],
                "量縮(5/50)": v["vol_5_vs_50"],
            })
    if rows:
        st.dataframe(rows, use_container_width=True)

elif page == "Short Scanner 空方掃描":
    st.title("空方分析系統 Short Scanner")
    render_data_banner(spy_meta)
    if spy_df is not None:
        short_df = scan_shorts(st.session_state.watchlist, spy_df)
        if not short_df.empty:
            st.dataframe(short_df, use_container_width=True, hide_index=True)
        else:
            st.info("目前觀察池無符合空方結構之標的。")

elif page == "Stock Detail 個股詳細":
    st.title("個股詳細與 J Law 8 階段分析")
    c_in1, c_in2 = st.columns([2, 1])
    with c_in1:
        tkr = st.text_input("輸入美股代號（支援所有美股與 $20 以下個股）", value="NVDA").strip().upper()
    with c_in2:
        market_suffix = st.selectbox("Moomoo 市場別", ["US", "MY", "SG"], index=0, key="moomoo_mkt")

    moomoo_url = f"https://www.moomoo.com/stock/{tkr}-{market_suffix}"
    st.link_button(f"開啟 Moomoo 即時看盤（{tkr} / {market_suffix}）", moomoo_url)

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
    st.write("- 目前階段：Phase 2 + Sub-$20 高波動掃描器")
    st.write("- 主觀察池數量：", len(st.session_state.watchlist))
    st.write("- 低價股掃描池數量：", len(st.session_state.sub20_watchlist))
    st.write("- 即時行情：未串接（盤中 5 分鐘 K 請用 Moomoo 人工確認）")

