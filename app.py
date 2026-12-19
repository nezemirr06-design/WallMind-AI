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
[data-testid="stMetric"] {
    background: #111c2e;
    border: 1px solid #26364f;
    padding: 15px;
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
    return yf.Ticker(symbol).history(
        period=period,
        interval=interval,
        auto_adjust=True
    )


@st.cache_data(ttl=900)
def load_news(symbol):
    try:
        articles = yf.Ticker(symbol).get_news(count=10)
        results = []

        for item in articles:
            content = item.get("content", {})

            provider = content.get("provider") or {}
            url_data = (
                content.get("clickThroughUrl")
                or content.get("canonicalUrl")
                or {}
            )

            url = (
                url_data.get("url", "")
                if isinstance(url_data, dict)
                else ""
            )

            results.append({
                "title": content.get("title", "Başlıksız haber"),
                "summary": content.get("summary") or "",
                "description": content.get("description") or "",
                "source": provider.get(
                    "displayName",
                    "Kaynak belirtilmemiş"
                ),
                "url": url,
                "published": (
                    content.get("pubDate")
                    or content.get("displayTime")
                    or "Tarih belirtilmemiş"
                )
            })

        return results

    except Exception:
        return []


# BAŞLIK
st.title("📈 WALLMIND AI")
st.caption("NASDAQ • Teknik Analiz • Piyasa Araştırma Paneli")
st.markdown("---")


# NASDAQ LİSTESİ
try:
    nasdaq = load_nasdaq()
except Exception:
    st.error("NASDAQ listesi yüklenemedi.")
    st.stop()


# SOL MENÜ
with st.sidebar:
    st.header("⚙️ Panel Ayarları")

    search = st.text_input(
        "Hisse veya şirket ara",
        placeholder="Apple veya AAPL"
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


# HİSSE VERİSİ
st.subheader(f"📊 {symbol} Analiz Ekranı")

with st.spinner("Veriler yükleniyor..."):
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

if len(df) < 3:
    st.error("Yeterli fiyat verisi bulunamadı.")
    st.stop()

data = add_indicators(df)
last = data.iloc[-1]
previous = data.iloc[-2]

change = (
    (last["Close"] - previous["Close"])
    / previous["Close"] * 100
    if previous["Close"] else 0
)

result = analyze(df)


# ÜST METRİKLER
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


# SEKME YAPISI
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Grafik",
    "🧠 Teknik Analiz",
    "📰 Haberler",
    "📋 Ham Veriler",
    "🔎 NASDAQ Tarayıcı"
])


# GRAFİK BÖLÜMÜ
with tab1:
    st.subheader("📈 Fiyat, Göstergeler ve Hacim")

    fig = make_subplots(
        rows=4,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.035,
        row_heights=[0.50, 0.17, 0.17, 0.16],
        subplot_titles=(
            "Fiyat ve Göstergeler",
            "RSI",
            "MACD",
            "Hacim Analizi"
        )
    )

    # MUM
    fig.add_trace(
        go.Candlestick(
            x=data.index,
            open=data["Open"],
            high=data["High"],
            low=data["Low"],
            close=data["Close"],
            name="Fiyat",
            increasing_line_color="#00d68f",
            decreasing_line_color="#ff5263"
        ),
        row=1, col=1
    )

    # EMA VE BOLLINGER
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

    # RSI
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

    # MACD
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
            name="MACD",
            mode="lines"
        ),
        row=3, col=1
    )

    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["MACD_Signal"],
            name="MACD Sinyal",
            mode="lines"
        ),
        row=3, col=1
    )

    # HACİM
    volume_colors = [
        "#00d68f" if close >= open_price else "#ff5263"
        for close, open_price in zip(
            data["Close"], data["Open"]
        )
    ]

    fig.add_trace(
        go.Bar(
            x=data.index,
            y=data["Volume"],
            name="İşlem Hacmi",
            marker_color=volume_colors,
            customdata=data["Close"],
            hovertemplate=(
                "Tarih: %{x|%d.%m.%Y %H:%M}<br>"
                "Hacim: %{y:,.0f}<br>"
                "Kapanış: $%{customdata:.2f}"
                "<extra></extra>"
            )
        ),
        row=4, col=1
    )

    # GRAFİK AYARLARI
    fig.update_layout(
        height=1100,
        template="plotly_dark",
        paper_bgcolor="#080d18",
        plot_bgcolor="#080d18",
        hovermode="x unified",
        dragmode="zoom",
        xaxis_rangeslider_visible=False,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        ),
        margin=dict(
            l=50,
            r=30,
            t=70,
            b=50
        )
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor="#26364f",
        showspikes=True,
        spikemode="across",
        spikesnap="cursor"
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor="#26364f"
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "scrollZoom": True,
            "displayModeBar": True,
            "displaylogo": False,
            "modeBarButtonsToAdd": [
                "drawline",
                "drawrect",
                "eraseshape"
            ]
        }
    )

    st.info(
        "Grafiği yakınlaştırmak için alan seçebilir, "
        "araç çubuğundan uzaklaştırabilir ve çift tıklayarak "
        "ilk görünüme dönebilirsin. Tarih ve fiyat değerleri "
        "grafik üzerinde gösterilir."
    )


# TEKNİK ANALİZ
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
        st.write("Tanınan bir mum formasyonu bulunamadı.")


# HABERLER
with tab3:
    st.subheader("📰 Detaylı Şirket Haberleri")

    news = load_news(symbol)

    if news:
        for article in news:
            with st.expander(article["title"]):
                st.caption(
                    f"Kaynak: {article['source']} | "
                    f"Tarih: {article['published']}"
                )

                if article["summary"]:
                    st.markdown("**Haber özeti**")
                    st.write(article["summary"])

                if article["description"]:
                    st.markdown("**Açıklama**")
                    st.write(article["description"])

                if not article["summary"] and not article["description"]:
                    st.info(
                        "Yayıncı ayrıntılı özet sağlamamış."
                    )

                if article["url"]:
                    st.markdown(
                        f"[Haberi kaynağında oku]({article['url']})"
                    )

    else:
        st.warning("Şu anda haber verisi alınamadı.")

    st.caption(
        "Haberler yayıncı tarafından sağlanan bilgilerle gösterilir. "
        "Henüz yapay zekâ haber yorumu yapılmamaktadır."
    )


# HAM VERİLER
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


# NASDAQ TARAMA
with tab5:
    st.subheader("🔎 NASDAQ Teknik Tarayıcı")

    st.write(
        "Seçilen NASDAQ şirketlerini geçmiş fiyat verileriyle "
        "inceler ve teknik koşulları sağlayanları listeler."
    )

    scan_limit = st.selectbox(
        "Tarama kapsamı",
        [30, 50, 100],
        index=0
    )

    if st.button("🚀 Taramayı Başlat", type="primary"):

        step = max(1, len(nasdaq) // scan_limit)

        scan_symbols = (
            nasdaq["Symbol"]
            .iloc[::step]
            .head(scan_limit)
            .tolist()
        )

        progress = st.progress(0)
        status = st.empty()

        candidates = []
        checked = 0

        for i, ticker_symbol in enumerate(scan_symbols):

            status.write(
                f"İnceleniyor: {ticker_symbol} "
                f"({i + 1}/{len(scan_symbols)})"
            )

            try:
                stock_data = load_stock(
                    ticker_symbol,
                    "6mo",
                    "1d"
                )

                if (
                    not stock_data.empty
                    and len(stock_data) >= 50
                ):
                    scan_result = analyze(stock_data)

                    if scan_result["score"] >= 4:
                        candidates.append({
                            "Sembol": ticker_symbol,
                            "Puan": scan_result["score"],
                            "Formasyonlar": ", ".join(
                                scan_result["patterns"]
                            ) or "Tanınan formasyon yok"
                        })

                checked += 1

            except Exception:
                pass

            progress.progress(
                (i + 1) / len(scan_symbols)
            )

        status.success(
            f"Tarama tamamlandı. {checked} şirket incelendi."
        )

        candidates.sort(
            key=lambda x: x["Puan"],
            reverse=True
        )

        st.markdown("---")
        st.subheader("📊 Teknik Araştırma Listesi")

        if candidates:
            st.caption(
                "Bunlar teknik koşulları sağlayan araştırma "
                "adaylarıdır; alım önerisi değildir."
            )

            st.dataframe(
                pd.DataFrame(candidates[:4]),
                use_container_width=True,
                hide_index=True
            )

            st.info(
                "Ayrıntılı inceleme için sol menüden "
                "hisse sembolünü aratıp seçebilirsin."
            )

        else:
            st.warning(
                "Bu taramada belirlenen teknik koşulları "
                "sağlayan şirket bulunamadı."
            )


# ALT BİLGİ
st.markdown("---")

st.caption(
    f"WallMind AI • {datetime.now().strftime('%d.%m.%Y %H:%M')}"
)

st.caption(
    "Eğitim ve araştırma amaçlıdır. Yatırım tavsiyesi değildir."
)
