import logging
from datetime import datetime
from typing import Optional, Tuple
import pandas as pd
import streamlit as st
import yfinance as yf
from config import CACHE_TTL_SECONDS, HISTORY_PERIOD

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def fetch_daily_data(ticker: str, period: str = HISTORY_PERIOD) -> Tuple[Optional[pd.DataFrame], dict]:
    meta = {
        "ticker": ticker,
        "source": "yfinance (Yahoo Finance)",
        "is_delayed": True,
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "last_bar_date": None,
        "error": None,
    }
    try:
        df = yf.Ticker(ticker).history(period=period, interval="1d", auto_adjust=False)
        if df is None or df.empty:
            meta["error"] = f"查無 {ticker} 的歷史資料"
            return None, meta
        df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.index = pd.to_datetime(df.index).tz_localize(None)
        df.dropna(subset=["Close"], inplace=True)
        if len(df) < 20:
            meta["error"] = f"{ticker} 歷史 K 線數量不足（僅 {len(df)} 筆）"
            return df, meta
        meta["last_bar_date"] = df.index[-1].strftime("%Y-%m-%d")
        return df, meta
    except Exception as e:
        meta["error"] = f"抓取 {ticker} 失敗: {e}"
        logger.error(meta["error"])
        return None, meta
