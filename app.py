import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from indicators import add_indicators, analyze
from datetime import datetime

st.set_page_config(
    page_title="WallMind AI",
    page_icon="📈",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #080d18;
    color: #e5e7eb;
}
[data-testid="stSidebar"] {
    background-color: #101827;
}
.metric-card {
    background: #111c2e;
    border: 1px solid #26364f;
    padding: 18px;
    border-radius: 12px;
}
h1, h2, h3 {
    color: #e5e7eb;
}
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=3600)
def load_nasdaq():
    url = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"
    data = pd.read_csv(url, sep="|")
    data = data[data["Test Issue"] == "N"]
    data = data[data["Symbol"].notna()]
    return data[["Symbol", "Security Name"]].copy()


@st.cache_data(ttl=300)
def load_stock(symbol, period, interval):
    ticker = yf.Ticker(symbol)
    data = ticker.history(
        period=period,
        interval=interval,
        auto_adjust=True
    )
    return data


@st.cache_data(ttl=900)
def load_news(symbol):
    try:
        news = yf.Ticker(symbol).news
        results = []

        for item in news[:8]:
            content = item.get("content", {})
            title = content.get("title")

            if title:
                results.append(title)

        return results
    except Exception:
        return []


st.title("📈 WALLMIND AI")
st.caption("NASDAQ • Teknik Analiz • Piyasa Araştırma Paneli")

st.markdown("---")

try:
    nasdaq = load_nasdaq()
except Exception as e:
    st.error("NASDAQ listesi yüklenemedi. İnternet bağlantısını kontrol et.")
    st.stop()

with st.sidebar:
    st.header("⚙️ Panel Ayarları")

    search = st.text_input(
        "Hisse veya şirket ara",
        placeholder="Örn: Apple veya AAPL"
    ).strip().upper()

    if search:
        matches = nasdaq[
            nasdaq["Symbol"].str.upper().str.contains(
                search, na=False
            )
            | nasdaq["Security Name"].str.upper().str.contains(
                search, na=False
            )
        ].head(50)

        choices = matches["Symbol"].tolist()
    else:
        choices = ["AAPL", "MSFT", "NVDA", "AMZN", "TSLA"]

    if not choices:
        st.warning("Eşleşme bulunamadı.")
        st.stop()

    symbol = st.selectbox("Hisse seç", choices)

    interval_choice = st.selectbox(
        "Grafik periyodu",
        ["Günlük", "15 Dakika"]
    )

    if interval_choice == "Günlük":
        period = "1y"
        interval = "1d"
    else:
        period = "60d"
        interval = "15m"

    st.markdown("---")
    st.caption("Veri kaynağı: Yahoo Finance")
    st.caption("Veriler gecikmeli veya eksik olabilir.")

st.subheader(f"📊 {symbol} Analiz Ekranı")

with st.spinner("Piyasa verileri yükleniyor..."):
    df = load_stock(symbol, period, interval)

if df.empty:
    st.error("Bu hisse için veri alınamadı.")
    st.stop()

if isinstance(df.columns, pd.MultiIndex):
    df.columns = df.columns.get_level_values(0)

required = ["Open", "High", "Low", "Close", "Volume"]
if not all(col in df.columns for col in required):
    st.error("Gerekli fiyat verileri bulunamadı.")
    st.stop()

df = df.dropna(subset=["Open", "High", "Low", "Close"])

data = add_indicators(df)
last = data.iloc[-1]
previous = data.iloc[-2] if len(data) > 1 else last

change = (
    (last["Close"] - previous["Close"])
    / previous["Close"] * 100
    if previous["Close"] else 0
)

result = analyze(df)

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Son Fiyat",
    f"${last['Close']:.2f}",
    f"{change:+.2f}%"
)

c2.metric(
    "RSI",
    f"{last['RSI']:.2f}" if pd.notna(last["RSI"]) else "—"
)

c3.metric(
    "MACD",
    f"{last['MACD']:.3f}" if pd.notna(last["MACD"]) else "—"
)

c4.metric(
    "Teknik Koşul Puanı",
    f"{result['score']}/6"
)

st.markdown("---")

tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Grafik",
    "🧠 Teknik Analiz",
    "📰 Haberler",
    "📋 Ham Veriler"
])

with tab1:
    st.subheader("Fiyat ve Mum Grafiği")

    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.60, 0.20, 0.20],
        subplot_titles=(
            "Fiyat ve Göstergeler",
            "RSI",
            "MACD"
        )
    )

    fig.add_trace(
        go.Candlestick(
            x=data.index,
            open=data["Open"],
            high=data["High"],
            low=data["Low"],
            close=data["Close"],
            name="Mum"
        ),
        row=1, col=1
    )

    for column, name in [
        ("EMA20", "EMA 20"),
        ("EMA50", "EMA 50"),
        ("EMA200", "EMA 200"),
        ("BB_Upper", "Bollinger Üst"),
        ("BB_Lower", "Bollinger Alt")
    ]:
        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data[column],
                name=name,
                mode="lines"
            ),
            row=1, col=1
        )

    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["RSI"],
            name="RSI",
            mode="lines"
        ),
        row=2, col=1
    )

    fig.add_hline(
        y=70,
        line_dash="dash",
        line_color="red",
        row=2, col=1
    )

    fig.add_hline(
        y=30,
        line_dash="dash",
        line_color="green",
        row=2, col=1
    )

    fig.add_trace(
        go.Bar(
            x=data.index,
            y=data["MACD_Hist"],
            name="MACD Histogram"
        ),
        row=3, col=1
    )

    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["MACD"],
            name="MACD"
        ),
        row=3, col=1
    )

    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["MACD_Signal"],
            name="MACD Sinyal"
        ),
        row=3, col=1
    )

    fig.update_layout(
        height=850,
        template="plotly_dark",
        paper_bgcolor="#080d18",
        plot_bgcolor="#080d18",
        xaxis_rangeslider_visible=False,
        legend_orientation="h"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Hacim Analizi")

    volume_fig = go.Figure()

    volume_fig.add_trace(
        go.Bar(
            x=data.index,
            y=data["Volume"],
            name="Hacim"
        )
    )

    volume_fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["VolumeAvg20"],
            name="20 Günlük Ortalama Hacim"
        )
    )

    volume_fig.update_layout(
        template="plotly_dark",
        height=350
    )

    st.plotly_chart(volume_fig, use_container_width=True)

with tab2:
    st.subheader("Teknik Koşullar")

    for condition, passed in result["conditions"].items():
        if passed:
            st.success(f"✓ {condition}")
        else:
            st.warning(f"○ {condition}")

    st.markdown("---")

    st.subheader("Diğer Göstergeler")

    a, b, c = st.columns(3)

    a.metric(
        "ADX",
        f"{last['ADX']:.2f}" if pd.notna(last["ADX"]) else "—"
    )

    b.metric(
        "ATR",
        f"{last['ATR']:.2f}" if pd.notna(last["ATR"]) else "—"
    )

    c.metric(
        "OBV",
        f"{last['OBV']:,.0f}" if pd.notna(last["OBV"]) else "—"
    )

    a, b, c = st.columns(3)

    a.metric(
        "VWAP",
        f"${last['VWAP']:.2f}" if pd.notna(last["VWAP"]) else "—"
    )

    b.metric(
        "Destek",
        f"${last['Support']:.2f}"
    )

    c.metric(
        "Direnç",
        f"${last['Resistance']:.2f}"
    )

    st.markdown("---")
    st.subheader("Mum Formasyonları")

    if result["patterns"]:
        for pattern in result["patterns"]:
            st.info(pattern)
    else:
        st.write("Son mumlarda tanınan bir formasyon bulunamadı.")

    st.caption(
        "Teknik koşul puanı geçmiş fiyat verilerinden hesaplanır. "
        "Tek başına gelecekteki fiyat hareketini göstermez."
    )

with tab3:
    st.subheader("Şirket Haberleri")

    news = load_news(symbol)

    if news:
        for headline in news:
            st.markdown(f"- {headline}")
    else:
        st.info("Şu anda haber başlığı alınamadı.")

    st.caption(
        "Bu sürüm haberleri listeler; henüz yapay zekâ ile "
        "haber yorumu veya duygu analizi yapmaz."
    )

with tab4:
    st.subheader("Son Fiyat Verileri")

    columns = [
        "Open", "High", "Low", "Close", "Volume",
        "EMA20", "EMA50", "EMA200", "RSI",
        "MACD", "ADX", "ATR", "OBV", "VWAP"
    ]

    st.dataframe(
        data[columns].tail(100).sort_index(ascending=False),
        use_container_width=True
    )

st.markdown("---")
st.caption(
    f"WallMind AI • Son güncelleme: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
)
st.caption(
    "Eğitim ve araştırma amaçlıdır. Yatırım tavsiyesi değildir."
)
