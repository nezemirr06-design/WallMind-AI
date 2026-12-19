import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime, timezone
from indicators import analyze

st.set_page_config(page_title="WallMind AI", page_icon="📈", layout="wide")
st.title("📈 WallMind AI")
st.caption("ABD hisseleri için eğitim amaçlı analiz ve sanal takip paneli — gerçek emir göndermez.")

st.warning(
    "Bu araç yatırım tavsiyesi değildir. Veriler gecikmeli, eksik veya hatalı olabilir. "
    "Gerçek para ile işlem yapmaz; yalnızca geçmiş fiyatlardan teknik göstergeler üretir."
)

DEFAULT_TICKERS = "AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA"
with st.sidebar:
    st.header("Tarama ayarları")
    ticker_text = st.text_area("Hisse sembolleri", DEFAULT_TICKERS, height=110)
    period = st.selectbox("Geçmiş veri", ["3mo", "6mo", "1y", "2y"], index=1)
    run = st.button("Analizi çalıştır", type="primary", use_container_width=True)
    st.caption("İlk kullanımda internet bağlantısı gerekir. Ücretsiz Yahoo Finance verileri garanti edilmiş gerçek zamanlı veri değildir.")

tickers = list(dict.fromkeys(
    t.strip().upper() for t in ticker_text.replace("\n", ",").split(",")
    if t.strip()
))
tickers = tickers[:50]

if not tickers:
    st.info("Sol menüye en az bir hisse sembolü gir.")
    st.stop()

if "results" not in st.session_state:
    st.session_state.results = None
if run or st.session_state.results is None:
    rows, frames = [], {}
    progress = st.progress(0)
    for i, symbol in enumerate(tickers):
        try:
            hist = yf.Ticker(symbol).history(period=period, interval="1d", auto_adjust=True)
            result = analyze(hist)
            if result:
                rows.append({"Hisse": symbol, **result})
                frames[symbol] = hist
        except Exception as exc:
            rows.append({"Hisse": symbol, "Durum": "Veri alınamadı", "Açıklama": str(exc)[:120]})
        progress.progress((i + 1) / len(tickers))
    progress.empty()
    st.session_state.results = (pd.DataFrame(rows), frames)

df, frames = st.session_state.results
if df.empty:
    st.error("Analiz edilecek veri bulunamadı. Sembolü ve internet bağlantını kontrol et.")
    st.stop()

st.subheader("Piyasa tarama sonuçları")
st.caption(f"Son güncelleme: {datetime.now().astimezone().strftime('%d.%m.%Y %H:%M:%S %Z')}")
st.dataframe(df, use_container_width=True, hide_index=True)

valid = [s for s in frames]
if valid:
    selected = st.selectbox("Grafiğini incele", valid)
    hist = frames[selected].copy()
    from indicators import add_indicators
    hist = add_indicators(hist)
    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=hist.index, open=hist["Open"], high=hist["High"],
        low=hist["Low"], close=hist["Close"], name=selected
    ))
    fig.add_trace(go.Scatter(x=hist.index, y=hist["EMA20"], name="EMA 20"))
    fig.add_trace(go.Scatter(x=hist.index, y=hist["EMA50"], name="EMA 50"))
    fig.update_layout(height=520, xaxis_rangeslider_visible=False, title=f"{selected} — günlük grafik")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Seçilen hisse için gösterge özeti")
    last = hist.dropna().iloc[-1] if not hist.dropna().empty else None
    if last is not None:
        c1, c2, c3 = st.columns(3)
        c1.metric("Son kapanış", f"${last['Close']:.2f}")
        c2.metric("RSI (14)", f"{last['RSI']:.1f}")
        c3.metric("MACD", f"{last['MACD']:.3f}")

st.divider()
st.subheader("Nasıl yorumlanmalı?")
st.markdown(
    "- **İzle:** Bazı teknik koşullar olumlu; tek başına işlem gerekçesi değildir.\n"
    "- **Nötr:** Göstergeler karışık veya belirgin değil.\n"
    "- **Dikkat:** Göstergeler zayıf ya da veri yetersiz.\n\n"
    "Bu ilk sürüm kural tabanlıdır; kendi kendine öğrenen bir yapay zekâ modeli değildir. "
    "Önce sanal takip ve geçmiş veri testleri için tasarlanmıştır."
)
