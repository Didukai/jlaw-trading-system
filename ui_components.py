import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

def render_data_banner(meta: dict):
    if not meta:
        return
    st.caption(
        f"資料來源：{meta.get('source', 'yfinance')} ｜ 最新日線：{meta.get('last_bar_date') or '未知'} ｜ "
        f"擷取時間：{meta.get('fetched_at') or '未知'} ｜ 日線延遲資料，不可冒充即時 5 分鐘 K"
    )

def plot_candlestick_with_mas(df, ticker: str, levels: dict = None):
    d = df.tail(120)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.75, 0.25])
    fig.add_trace(go.Candlestick(
        x=d.index, open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"],
        name=ticker, increasing_line_color="#26a69a", decreasing_line_color="#ef5350"
    ), row=1, col=1)
    for ma, color in {"MA10": "#fdd835", "MA20": "#42a5f5", "MA50": "#ab47bc", "MA200": "#ff7043"}.items():
        if ma in d.columns and d[ma].notna().any():
            fig.add_trace(go.Scatter(x=d.index, y=d[ma], mode="lines", name=ma, line=dict(width=1.4, color=color)), row=1, col=1)
    if levels:
        fig.add_hline(y=levels["resistance_20d"], line_dash="dash", line_color="#ef5350", row=1, col=1)
        fig.add_hline(y=levels["support_20d"], line_dash="dash", line_color="#26a69a", row=1, col=1)
    vol_colors = ["#26a69a" if c >= o else "#ef5350" for o, c in zip(d["Open"], d["Close"])]
    fig.add_trace(go.Bar(x=d.index, y=d["Volume"], name="成交量", marker_color=vol_colors, showlegend=False), row=2, col=1)
    fig.update_layout(template="plotly_dark", xaxis_rangeslider_visible=False, height=520, margin=dict(l=10, r=10, t=30, b=10))
    return fig
