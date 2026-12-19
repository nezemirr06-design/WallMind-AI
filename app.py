import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from indicators import add_indicators

st.set_page_config(
    page_title="WallMind AI",
    page_icon="📈",
    layout="wide"
)

st.title("📈 WallMind AI")
st.caption("NASDAQ Hisse Arama ve Eğitim Paneli")

st.warning(
    "Bu uygulama eğitim amaçlıdır. "
    "Alım-satım tavsiyesi vermez."
)

@st.cache_data(ttl=3600)
def load_nasdaq_list():
    url = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"

    df = pd.read_csv(
        url,
        sep="|",
        on_bad_lines="skip"
    )

    df = df.dropna(subset=["Symbol", "Security Name"])
    df = df[df["Symbol"] != "File Creation Time"]
    df = df[df["Test Issue"] == "N"]

    return df

try:
    stocks = load_nasdaq_list()
    st.success(f"NASDAQ sembol listesi yüklendi: {len(stocks)} kayıt")
except Exception as e:
    st.error(f"NASDAQ listesi yüklenemedi: {e}")
    st.stop()

st.subheader("🔎 Hisse Ara")

query = st.text_input(
    "Şirket adı veya hisse sembolü yaz",
    placeholder="Örnek: NVIDIA veya NVDA"
).strip()

if query:
    matches = stocks[
        stocks["Symbol"].str.contains(query, case=False, na=False)
        | stocks["Security Name"].str.contains(query, case=False, na=False)
    ].head(100)

    if matches.empty:
        st.warning("Eşleşen hisse bulunamadı.")
        st.stop()

    options = {
        f"{row.Symbol} — {row['Security Name']}": row.Symbol
        for _, row in matches.iterrows()
    }

    selected = st.selectbox(
        "Bulunan hisseler",
        list(options.keys())
    )

    symbol = options[selected]

    if st.button("Hisse Verilerini Getir"):
        with st.spinner("Geçmiş veriler alınıyor..."):
            try:
                data = yf.Ticker(symbol).history(
                    period="1y",
                    interval="1d",
                    auto_adjust=True
                )

                if data.empty:
                    st.error("Bu sembol için veri bulunamadı.")
                    st.stop()

                data = add_indicators(data)

                st.subheader(f"{symbol} — Geçmiş Veriler")

                st.metric(
                    "Son kapanış",
                    f"${data['Close'].iloc[-1]:.2f}"
                )

                st.line_chart(
                    data[["Close", "EMA20", "EMA50"]]
                )

                st.subheader("Teknik göstergeler")
                st.dataframe(data.tail(10), use_container_width=True)

                fig = go.Figure(data=[
                    go.Candlestick(
                        x=data.index,
                        open=data["Open"],
                        high=data["High"],
                        low=data["Low"],
                        close=data["Close"],
                        name=symbol
                    )
                ])

                fig.update_layout(
                    title=f"{symbol} Fiyat Grafiği",
                    xaxis_rangeslider_visible=False
                )

                st.plotly_chart(fig, use_container_width=True)

            except Exception as e:
                st.error(f"Veri alınırken hata oluştu: {e}")
else:
    st.info("Başlamak için şirket adı veya sembol yaz.")
