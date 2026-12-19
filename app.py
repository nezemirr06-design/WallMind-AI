import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime

from indicators import analyze, add_indicators

st.set_page_config(
    page_title="WallMind AI",
    page_icon="📈",
    layout="wide"
)

st.title("📈 WallMind AI")
st.caption("ABD Borsası Akıllı Hisse Tarama Paneli")

st.warning(
    "Eğitim amaçlı teknik analiz aracıdır. "
    "Alım-satım tavsiyesi veya kazanç garantisi vermez."
)

with st.sidebar:
    st.header("Tarama Ayarları")

    ticker_text = st.text_area(
        "Hisse sembolleri",
        "AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA",
        height=180
    )

    period = st.selectbox(
        "Geçmiş veri",
        ["3mo", "6mo", "1y", "2y"],
        index=2
    )

    run = st.button(
        "🚀 Tüm Hisseleri Tara",
        type="primary",
        use_container_width=True
    )

tickers = list(dict.fromkeys(
    t.strip().upper()
    for t in ticker_text.replace("\n", ",").split(",")
    if t.strip()
))

if not tickers:
    st.info("Lütfen hisse sembolü gir.")
    st.stop()

if "results" not in st.session_state:
    st.session_state.results = None

if run or st.session_state.results is None:

    rows = []
    frames = {}

    progress = st.progress(0)
    status = st.empty()

    for i, symbol in enumerate(tickers):

        status.write(f"Analiz ediliyor: {symbol}")

        try:
            hist = yf.Ticker(symbol).history(
                period=period,
                interval="1d",
                auto_adjust=True
            )

            result = analyze(hist)

            if result and "Kapanış ($)" in result:
                rows.append({
                    "Hisse": symbol,
                    **result
                })
                frames[symbol] = hist

        except Exception:
            pass

        progress.progress((i + 1) / len(tickers))

    progress.empty()
    status.empty()

    st.session_state.results = (
        pd.DataFrame(rows),
        frames
    )

if st.session_state.results is None:
    st.stop()

df, frames = st.session_state.results

if df.empty:
    st.error("Geçerli analiz sonucu bulunamadı.")
    st.stop()

st.caption(
    "Son tarama: " +
    datetime.now().strftime("%d.%m.%Y %H:%M")
)

st.subheader("📊 Piyasa Tarama Sonuçları")

st.dataframe(
    df,
    use_container_width=True,
    hide_index=True
)

st.subheader("⭐ Olumlu Teknik Görünüm")

positive = df[
    df["Teknik puan"] >= 2
].sort_values(
    "Teknik puan",
    ascending=False
)

if positive.empty:
    st.info("Şu anda olumlu teknik puana sahip hisse bulunamadı.")
else:
    st.dataframe(
        positive,
        use_container_width=True,
        hide_index=True
    )

st.divider()

st.subheader("📈 Hisse Grafikleri")

if frames:

    selected = st.selectbox(
        "İncelenecek hisse",
        list(frames.keys())
    )

    hist = add_indicators(
        frames[selected].copy()
    )

    fig = go.Figure()

    fig.add_trace(go.Candlestick(
        x=hist.index,
        open=hist["Open"],
        high=hist["High"],
        low=hist["Low"],
        close=hist["Close"],
        name=selected
    ))

    fig.add_trace(go.Scatter(
        x=hist.index,
        y=hist["EMA20"],
        name="EMA 20"
    ))

    fig.add_trace(go.Scatter(
        x=hist.index,
        y=hist["EMA50"],
        name="EMA 50"
    ))

    fig.update_layout(
        height=550,
        xaxis_rangeslider_visible=False
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

st.caption(
    "WallMind AI | Teknik analiz ve sanal takip. "
    "Veriler gecikmeli veya eksik olabilir."
)
