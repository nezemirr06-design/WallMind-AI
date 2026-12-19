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

# -------------------------
# TASARIM
# -------------------------

st.markdown("""
<style>
.stApp {
    background: #080d18;
    color: #e5e7eb;
}
[data-testid="stSidebar"] {
    background: #101827;
}
[data-testid="stMetric"] {
    background: #111c2e;
    border: 1px solid #26364f;
    padding: 13px;
    border-radius: 12px;
}
h1, h2, h3 {
    color: #e5e7eb;
}
</style>
""", unsafe_allow_html=True)


# -------------------------
# VERİ FONKSİYONLARI
# -------------------------

@st.cache_data(ttl=3600)
def load_nasdaq():
    url = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"

    df = pd.read_csv(url, sep="|")
    df = df[df["Test Issue"] == "N"]
    df = df[df["Symbol"].notna()]

    return df[["Symbol", "Security Name"]].copy()


@st.cache_data(ttl=300)
def load_stock(symbol, period, interval):
    df = yf.Ticker(symbol).history(
        period=period,
        interval=interval,
        auto_adjust=True
    )

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    return df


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
                "source": provider.get("displayName", "Bilinmiyor"),
                "url": url,
                "date": content.get("pubDate", "")
            })

        return results

    except Exception:
        return []


def get_value(row, column):
    value = row.get(column, None)

    if value is None or pd.isna(value):
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


# -------------------------
# BAŞLIK
# -------------------------

st.title("📈 WALLMIND AI")
st.caption("NASDAQ • Teknik Analiz • Piyasa Araştırma Paneli")
st.markdown("---")


# -------------------------
# NASDAQ LİSTESİ
# -------------------------

try:
    nasdaq = load_nasdaq()
except Exception:
    st.error("NASDAQ şirket listesi yüklenemedi.")
    st.stop()


# -------------------------
# SOL MENÜ
# -------------------------

with st.sidebar:
    st.header("⚙️ Panel Ayarları")

    search = st.text_input(
        "Hisse veya şirket ara",
        placeholder="AAPL veya Apple"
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
        st.warning("Hisse bulunamadı.")
        st.stop()

    symbol = st.selectbox("Hisse seç", choices)

    interval_choice = st.selectbox(
        "Grafik periyodu",
        ["Günlük", "15 Dakikalık"]
    )

    if interval_choice == "Günlük":
        period = "5y"
        interval = "1d"
    else:
        period = "60d"
        interval = "15m"

    st.markdown("---")
    st.caption("Veri kaynağı: Yahoo Finance")


# -------------------------
# HİSSE VERİLERİ
# -------------------------

with st.spinner(f"{symbol} verileri yükleniyor..."):
    df = load_stock(symbol, period, interval)

if df.empty:
    st.error("Hisse verisi alınamadı.")
    st.stop()

required = ["Open", "High", "Low", "Close", "Volume"]

if not all(column in df.columns for column in required):
    st.error("Fiyat verilerinde eksik sütun var.")
    st.stop()

df = df.dropna(subset=["Open", "High", "Low", "Close"])

if len(df) < 3:
    st.error("Grafik için yeterli veri yok.")
    st.stop()

try:
    data = add_indicators(df.copy())
except Exception as e:
    st.error(f"Teknik göstergeler hesaplanamadı: {e}")
    st.stop()

try:
    result = analyze(df.copy())
except Exception:
    result = {
        "score": 0,
        "reasons": [],
        "patterns": [],
        "conditions": {}
    }

last = data.iloc[-1]
previous = data.iloc[-2]

price = float(last["Close"])

change = (
    (price - float(previous["Close"]))
    / float(previous["Close"]) * 100
    if float(previous["Close"]) != 0 else 0
)


# -------------------------
# ÜST BİLGİLER
# -------------------------

st.subheader(f"{symbol} · Piyasa Özeti")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Son fiyat",
    f"${price:,.2f}",
    f"{change:+.2f}%"
)

rsi = get_value(last, "RSI")
macd = get_value(last, "MACD")

c2.metric(
    "RSI",
    f"{rsi:.2f}" if rsi is not None else "—"
)

c3.metric(
    "MACD",
    f"{macd:.3f}" if macd is not None else "—"
)

c4.metric(
    "Teknik puan",
    f"{result.get('score', 0)}/6"
)


# -------------------------
# SEKME YAPISI
# -------------------------

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Grafik",
    "🧠 Teknik Analiz",
    "📰 Haberler",
    "📋 Veriler",
    "🔎 NASDAQ Tarayıcı"
])


# ==================================================
# TEK ANA GRAFİK: FİYAT + HACİM
# ==================================================

with tab1:

    st.subheader("Fiyat ve Hacim")

    chart_data = data.copy()

    if chart_data.empty:
        st.warning("Grafik verisi bulunamadı.")
        st.stop()

    # Tek grafik penceresi, iki bölüm:
    # Üst bölüm fiyat, alt bölüm hacim.
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.025,
        row_heights=[0.78, 0.22],
        subplot_titles=("Fiyat", "İşlem Hacmi")
    )

    # Mum grafiği
    fig.add_trace(
        go.Candlestick(
            x=chart_data.index,
            open=chart_data["Open"],
            high=chart_data["High"],
            low=chart_data["Low"],
            close=chart_data["Close"],
            name="Fiyat",
            increasing_line_color="#00c98d",
            decreasing_line_color="#f05260",
            increasing_fillcolor="#00c98d",
            decreasing_fillcolor="#f05260",
            hovertemplate=(
                "Tarih: %{x|%d.%m.%Y}<br>"
                "Açılış: $%{open:.2f}<br>"
                "En yüksek: $%{high:.2f}<br>"
                "En düşük: $%{low:.2f}<br>"
                "Kapanış: $%{close:.2f}"
                "<extra></extra>"
            )
        ),
        row=1,
        col=1
    )

    # Hacim renkleri
    volume_colors = [
        "#00c98d" if close >= open_price else "#f05260"
        for close, open_price in zip(
            chart_data["Close"],
            chart_data["Open"]
        )
    ]

    # Hacim çubukları
    fig.add_trace(
        go.Bar(
            x=chart_data.index,
            y=chart_data["Volume"],
            name="Hacim",
            marker_color=volume_colors,
            hovertemplate=(
                "Tarih: %{x|%d.%m.%Y}<br>"
                "Hacim: %{y:,.0f}"
                "<extra></extra>"
            )
        ),
        row=2,
        col=1
    )

    # Tarih kısayolları
    if interval == "1d":
        range_buttons = [
            dict(
                count=1,
                label="1A",
                step="month",
                stepmode="backward"
            ),
            dict(
                count=3,
                label="3A",
                step="month",
                stepmode="backward"
            ),
            dict(
                count=6,
                label="6A",
                step="month",
                stepmode="backward"
            ),
            dict(
                count=1,
                label="1Y",
                step="year",
                stepmode="backward"
            ),
            dict(
                count=5,
                label="5Y",
                step="year",
                stepmode="backward"
            ),
            dict(
                label="Tümü",
                step="all"
            )
        ]
    else:
        range_buttons = [
            dict(
                count=1,
                label="1G",
                step="day",
                stepmode="backward"
            ),
            dict(
                count=5,
                label="5G",
                step="day",
                stepmode="backward"
            ),
            dict(
                count=1,
                label="1A",
                step="month",
                stepmode="backward"
            ),
            dict(
                count=3,
                label="3A",
                step="month",
                stepmode="backward"
            ),
            dict(
                label="Tümü",
                step="all"
            )
        ]

    fig.update_layout(
        template="plotly_dark",
        height=720,
        paper_bgcolor="#080d18",
        plot_bgcolor="#080d18",
        hovermode="x",
        dragmode="pan",
        showlegend=False,
        margin=dict(l=15, r=65, t=80, b=25),
        font=dict(color="#e5e7eb")
    )

    # Tarih butonları ve alt kaydırıcı
    fig.update_xaxes(
        type="date",
        rangeselector=dict(
            buttons=range_buttons,
            bgcolor="#152238",
            activecolor="#176b50",
            font=dict(color="white")
        ),
        showgrid=True,
        gridcolor="#26364f",
        showspikes=True,
        spikemode="across",
        spikesnap="cursor"
    )

    # Kaydırıcıyı yalnızca alt tarih ekseninde göster
    fig.update_xaxes(
        rangeslider=dict(
            visible=True,
            thickness=0.07,
            bgcolor="#101827",
            bordercolor="#26364f"
        ),
        row=2,
        col=1
    )

    # Fiyat ekseni sağda
    fig.update_yaxes(
        title_text="Fiyat ($)",
        side="right",
        showgrid=True,
        gridcolor="#26364f",
        row=1,
        col=1
    )

    # Hacim ekseni
    fig.update_yaxes(
        title_text="Hacim",
        side="right",
        showgrid=True,
        gridcolor="#26364f",
        tickformat="~s",
        row=2,
        col=1
    )

    # Grafiği göster
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "scrollZoom": True,
            "displayModeBar": True,
            "displaylogo": False,
            "modeBarButtonsToRemove": [
                "select2d",
                "lasso2d",
                "zoom2d",
                "autoScale2d"
            ],
            "doubleClick": "reset"
        }
    )

    st.caption(
        "Basılı tutup sağa-sola sürükleyerek grafiği kaydır. "
        "Fare tekerleğiyle yakınlaştır. "
        "Alttaki tarih kaydırıcısını kullanarak dönem değiştir."
    )

    st.markdown("---")
    st.subheader("Son Hacim Bilgileri")

    volume = get_value(last, "Volume")
    volume_avg = get_value(last, "VolumeAvg20")
    volume_ratio = get_value(last, "VolumeRatio")

    v1, v2, v3 = st.columns(3)

    v1.metric(
        "Son işlem hacmi",
        f"{volume:,.0f}" if volume is not None else "—"
    )

    v2.metric(
        "20 günlük ortalama",
        f"{volume_avg:,.0f}" if volume_avg is not None else "—"
    )

    v3.metric(
        "Hacim oranı",
        f"{volume_ratio:.2f}x" if volume_ratio is not None else "—"
    )


# ==================================================
# TEKNİK ANALİZ
# ==================================================

with tab2:

    st.subheader("Teknik Göstergeler")

    indicators = [
        ("RSI", "RSI"),
        ("MACD", "MACD"),
        ("ADX", "ADX"),
        ("ATR", "ATR"),
        ("OBV", "OBV"),
        ("VWAP", "VWAP"),
        ("EMA 20", "EMA20"),
        ("EMA 50", "EMA50"),
        ("EMA 200", "EMA200"),
        ("Destek", "Support"),
        ("Direnç", "Resistance")
    ]

    for i in range(0, len(indicators), 3):
        cols = st.columns(3)

        for j, (label, column) in enumerate(
            indicators[i:i + 3]
        ):
            value = get_value(last, column)

            if value is None:
                text_value = "—"
            elif column == "OBV":
                text_value = f"{value:,.0f}"
            else:
                text_value = f"{value:,.2f}"

            cols[j].metric(label, text_value)

    st.markdown("---")
    st.subheader("Teknik Koşullar")

    conditions = result.get("conditions", {})

    if conditions:
        for condition, passed in conditions.items():
            if passed:
                st.success(f"✓ {condition}")
            else:
                st.warning(f"○ {condition}")
    else:
        st.info("Teknik koşul bilgisi bulunamadı.")

    st.markdown("---")
    st.subheader("Mum Formasyonları")

    patterns = result.get("patterns", [])

    if patterns:
        for pattern in patterns:
            st.info(pattern)
    else:
        st.write("Tanınan bir formasyon bulunamadı.")


# ==================================================
# HABERLER
# ==================================================

with tab3:

    st.subheader("📰 Şirket Haberleri")

    news = load_news(symbol)

    if news:
        for article in news:
            with st.expander(article["title"]):

                st.caption(
                    f"{article['source']} · {article['date']}"
                )

                if article["summary"]:
                    st.write(article["summary"])

                if article["description"]:
                    st.write(article["description"])

                if not article["summary"] and not article["description"]:
                    st.info(
                        "Yayıncı haberin ayrıntılı özetini sağlamamış."
                    )

                if article["url"]:
                    st.markdown(
                        f"[Haberi kaynağında oku]({article['url']})"
                    )
    else:
        st.warning("Haber alınamadı.")


# ==================================================
# HAM VERİLER
# ==================================================

with tab4:

    st.subheader("Fiyat Geçmişi")

    st.dataframe(
        data.tail(100).sort_index(ascending=False),
        use_container_width=True
    )


# ==================================================
# NASDAQ TARAMA
# ==================================================

with tab5:

    st.subheader("NASDAQ Teknik Tarayıcı")

    st.write(
        "Seçilen şirketlerin geçmiş fiyat verileri "
        "teknik koşullar bakımından incelenir."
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

        for i, ticker in enumerate(scan_symbols):

            status.write(
                f"İnceleniyor: {ticker} "
                f"({i + 1}/{len(scan_symbols)})"
            )

            try:
                stock_data = load_stock(
                    ticker,
                    "6mo",
                    "1d"
                )

                if not stock_data.empty and len(stock_data) >= 50:
                    scan_result = analyze(stock_data)

                    if scan_result["score"] >= 4:
                        candidates.append({
                            "Sembol": ticker,
                            "Teknik puan": scan_result["score"],
                            "Formasyon": ", ".join(
                                scan_result["patterns"]
                            ) or "Yok"
                        })

            except Exception:
                pass

            progress.progress(
                (i + 1) / len(scan_symbols)
            )

        status.success("Tarama tamamlandı.")

        candidates.sort(
            key=lambda x: x["Teknik puan"],
            reverse=True
        )

        if candidates:
            st.dataframe(
                pd.DataFrame(candidates[:10]),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.warning(
                "Belirlenen koşulları sağlayan hisse bulunamadı."
            )


# -------------------------
# ALT BİLGİ
# -------------------------

st.markdown("---")

st.caption(
    f"WallMind AI · {datetime.now().strftime('%d.%m.%Y %H:%M')}"
)

st.caption(
    "Eğitim ve araştırma amaçlıdır. "
    "Yatırım tavsiyesi değildir."
)
