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


# VERİ FONKSİYONLARI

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


@st.cache_data(ttl=300)
def load_daily_summary(symbol):
    df = yf.Ticker(symbol).history(
        period="1mo",
        interval="1d",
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


@st.cache_data(ttl=3600)
def load_financials(symbol):
    try:
        info = yf.Ticker(symbol).get_info()
        return info if isinstance(info, dict) else {}
    except Exception:
        return {}


def get_value(row, column):
    value = row.get(column, None)

    if value is None or pd.isna(value):
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def format_money(value):
    if value is None:
        return "Veri yok"

    try:
        value = float(value)
        if abs(value) >= 1_000_000_000:
            return f"${value / 1_000_000_000:,.2f} milyar"
        elif abs(value) >= 1_000_000:
            return f"${value / 1_000_000:,.2f} milyon"
        else:
            return f"${value:,.2f}"
    except (TypeError, ValueError):
        return "Veri yok"


def format_percent(value):
    if value is None:
        return "Veri yok"

    try:
        return f"{float(value) * 100:.2f}%"
    except (TypeError, ValueError):
        return "Veri yok"


def period_summary(period_data):
    if period_data is None or len(period_data) < 2:
        return None

    first_price = float(period_data["Close"].iloc[0])
    last_price = float(period_data["Close"].iloc[-1])

    if first_price == 0:
        return None

    change = (
        (last_price - first_price) / first_price
    ) * 100

    return {
        "change": change,
        "highest": float(period_data["High"].max()),
        "lowest": float(period_data["Low"].min()),
        "volume": float(period_data["Volume"].sum()),
        "close": last_price
    }


def make_line_chart(df, columns, title, height=350):
    fig = go.Figure()

    for column, label in columns:
        if column in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df[column],
                    name=label,
                    mode="lines"
                )
            )

    fig.update_layout(
        title=title,
        template="plotly_dark",
        height=height,
        paper_bgcolor="#080d18",
        plot_bgcolor="#080d18",
        hovermode="x unified",
        margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(orientation="h")
    )

    fig.update_xaxes(gridcolor="#26364f")
    fig.update_yaxes(gridcolor="#26364f")

    return fig


# BAŞLIK

st.title("📈 WALLMIND AI")
st.caption("NASDAQ • Teknik Analiz • Finansal Araştırma Paneli")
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

    st.caption("Veri kaynağı: Yahoo Finance")


# HİSSE VERİLERİ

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
    st.error("Yeterli veri bulunamadı.")
    st.stop()

try:
    data = add_indicators(df.copy())
    result = analyze(df.copy())
except Exception as e:
    st.error(f"Analiz verileri hazırlanamadı: {e}")
    st.stop()

last = data.iloc[-1]
previous = data.iloc[-2]

price = float(last["Close"])
previous_price = float(previous["Close"])

change = (
    (price - previous_price) / previous_price * 100
    if previous_price else 0
)


# GÜNLÜK VE HAFTALIK ÖZET

try:
    daily_data = load_daily_summary(symbol)

    if not daily_data.empty:
        daily_data = daily_data.dropna(
            subset=["Open", "High", "Low", "Close"]
        )
except Exception:
    daily_data = pd.DataFrame()

if len(daily_data) >= 2:
    day_info = period_summary(daily_data.tail(2))
    week_info = period_summary(daily_data.tail(6))
else:
    day_info = None
    week_info = None


# ÜST BİLGİLER

st.subheader(f"{symbol} · Piyasa Özeti")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Son fiyat",
    f"${price:,.2f}",
    f"{change:+.2f}%"
)

rsi = get_value(last, "RSI")
macd = get_value(last, "MACD")

c2.metric("RSI", f"{rsi:.2f}" if rsi is not None else "—")
c3.metric("MACD", f"{macd:.3f}" if macd is not None else "—")
c4.metric("Teknik puan", f"{result.get('score', 0)}/6")


# SEKME YAPISI

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Grafik",
    "🧠 Teknik Analiz",
    "📰 Haberler",
    "📋 Veriler",
    "🔎 NASDAQ Tarayıcı"
])


# GRAFİK

with tab1:

    st.subheader("Fiyat ve Hacim")

    chart_data = data.copy()

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.025,
        row_heights=[0.78, 0.22],
        subplot_titles=(
            "Hisse Fiyatı (USD)",
            "İşlem Hacmi (Hisse Adedi)"
        )
    )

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
                "<b>%{x|%d.%m.%Y}</b><br>"
                "Açılış: <b>$%{open:,.2f}</b><br>"
                "En yüksek: <b>$%{high:,.2f}</b><br>"
                "En düşük: <b>$%{low:,.2f}</b><br>"
                "Kapanış: <b>$%{close:,.2f}</b>"
                "<extra></extra>"
            )
        ),
        row=1,
        col=1
    )

    volume_colors = [
        "#00c98d" if close >= open_price else "#f05260"
        for close, open_price in zip(
            chart_data["Close"],
            chart_data["Open"]
        )
    ]

    fig.add_trace(
        go.Bar(
            x=chart_data.index,
            y=chart_data["Volume"],
            name="İşlem Hacmi",
            marker_color=volume_colors,
            hovertemplate=(
                "<b>%{x|%d.%m.%Y}</b><br>"
                "İşlem gören hisse: <b>%{y:,.0f}</b>"
                "<extra></extra>"
            )
        ),
        row=2,
        col=1
    )

    if interval == "1d":
        buttons = [
            dict(count=1, label="1G", step="day",
                 stepmode="backward"),
            dict(count=7, label="1H", step="day",
                 stepmode="backward"),
            dict(count=1, label="1A", step="month",
                 stepmode="backward"),
            dict(count=3, label="3A", step="month",
                 stepmode="backward"),
            dict(count=6, label="6A", step="month",
                 stepmode="backward"),
            dict(count=1, label="1Y", step="year",
                 stepmode="backward"),
            dict(count=5, label="5Y", step="year",
                 stepmode="backward"),
            dict(label="Tümü", step="all")
        ]
    else:
        buttons = [
            dict(count=1, label="1G", step="day",
                 stepmode="backward"),
            dict(count=7, label="1H", step="day",
                 stepmode="backward"),
            dict(count=1, label="1A", step="month",
                 stepmode="backward"),
            dict(count=3, label="3A", step="month",
                 stepmode="backward"),
            dict(label="Tümü", step="all")
        ]

    fig.update_layout(
        template="plotly_dark",
        height=600,
        paper_bgcolor="#080d18",
        plot_bgcolor="#080d18",
        hovermode="closest",
        dragmode="pan",
        showlegend=False,
        margin=dict(l=15, r=85, t=65, b=25),
        font=dict(color="#e5e7eb"),
        uirevision=f"{symbol}-{interval}"
    )

    fig.update_xaxes(
        rangeselector=dict(
            buttons=buttons,
            bgcolor="#152238",
            activecolor="#176b50",
            font=dict(color="white")
        ),
        showgrid=True,
        gridcolor="#26364f",
        row=1,
        col=1
    )

    fig.update_xaxes(
        title_text="Tarih",
        showgrid=True,
        gridcolor="#26364f",
        row=2,
        col=1
    )

    fig.update_yaxes(
        title_text="Fiyat (USD)",
        side="right",
        tickprefix="$",
        tickformat=",.2f",
        separatethousands=True,
        showgrid=True,
        gridcolor="#26364f",
        row=1,
        col=1
    )

    fig.update_yaxes(
        title_text="Hisse adedi",
        side="right",
        tickformat=",.0f",
        separatethousands=True,
        showgrid=True,
        gridcolor="#26364f",
        row=2,
        col=1
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "scrollZoom": True,
            "displayModeBar": True,
            "displaylogo": False,
            "responsive": True,
            "doubleClick": "reset",
            "modeBarButtonsToRemove": [
                "select2d",
                "lasso2d",
                "zoom2d",
                "autoScale2d",
                "drawline",
                "drawrect",
                "eraseshape"
            ]
        }
    )

    st.caption(
        "Mumun üzerine geldiğinde açılış, yüksek, düşük ve kapanış "
        "fiyatlarını görebilirsin. Basılı tutup sürükleyerek grafiği "
        "kaydırabilirsin."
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

    st.markdown("---")
    st.subheader("📊 Son Gün ve Son Hafta Özeti")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Son işlem günü")

        if day_info:
            st.metric(
                "Kapanış fiyatı",
                f"${day_info['close']:,.2f}",
                f"{day_info['change']:+.2f}%"
            )

            st.write(
                f"En yüksek: **${float(daily_data.iloc[-1]['High']):,.2f}**"
            )
            st.write(
                f"En düşük: **${float(daily_data.iloc[-1]['Low']):,.2f}**"
            )
            st.write(
                f"İşlem hacmi: **{float(daily_data.iloc[-1]['Volume']):,.0f} hisse**"
            )
        else:
            st.info("Günlük özet için yeterli veri yok.")

    with col2:
        st.markdown("### Son 5 işlem günü")

        if week_info:
            st.metric(
                "Haftalık kapanış",
                f"${week_info['close']:,.2f}",
                f"{week_info['change']:+.2f}%"
            )

            st.write(
                f"En yüksek: **${week_info['highest']:,.2f}**"
            )
            st.write(
                f"En düşük: **${week_info['lowest']:,.2f}**"
            )
            st.write(
                f"Toplam hacim: **{week_info['volume']:,.0f} hisse**"
            )
        else:
            st.info("Haftalık özet için yeterli veri yok.")


# TEKNİK ANALİZ

with tab2:

    st.title("🧠 Teknik Analiz Paneli")

    st.caption(
        "Göstergeler, fiyat hareketlerini ve geçmiş verileri incelemek içindir."
    )

    # 1. GÖSTERGE DEĞERLERİ

    st.subheader("📊 Gösterge Değerleri")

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

        for j, (label, column) in enumerate(indicators[i:i + 3]):
            value = get_value(last, column)

            if value is None:
                text_value = "—"
            elif column == "OBV":
                text_value = f"{value:,.0f}"
            else:
                text_value = f"{value:,.2f}"

            cols[j].metric(label, text_value)

    # 2. RSI

    st.markdown("---")
    st.subheader("📉 RSI Analizi")

    if "RSI" in data.columns:

        rsi_fig = go.Figure()

        rsi_fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["RSI"],
                name="RSI",
                line=dict(color="#b58cff", width=2)
            )
        )

        rsi_fig.add_hline(
            y=70,
            line_dash="dash",
            line_color="#f05260",
            annotation_text="70"
        )

        rsi_fig.add_hline(
            y=30,
            line_dash="dash",
            line_color="#00c98d",
            annotation_text="30"
        )

        rsi_fig.add_hline(
            y=50,
            line_dash="dot",
            line_color="#9ca3af"
        )

        rsi_fig.update_layout(
            title="RSI Göstergesi",
            template="plotly_dark",
            height=350,
            paper_bgcolor="#080d18",
            plot_bgcolor="#080d18",
            yaxis=dict(range=[0, 100]),
            margin=dict(l=10, r=10, t=50, b=10)
        )

        st.plotly_chart(rsi_fig, use_container_width=True)

        if rsi is not None:
            if rsi >= 70:
                st.warning("RSI 70 veya üzerinde. Geçmiş fiyat hareketlerinde güçlü yükseliş momentumu görülüyor.")
            elif rsi <= 30:
                st.info("RSI 30 veya altında. Geçmiş fiyat hareketlerinde zayıf momentum görülüyor.")
            else:
                st.success("RSI 30 ile 70 arasında.")

    else:
        st.info("RSI verisi bulunamadı.")

    # 3. MACD

    st.markdown("---")
    st.subheader("📈 MACD Analizi")

    macd_signal_col = None

    if "MACD_signal" in data.columns:
        macd_signal_col = "MACD_signal"
    elif "MACD_Signal" in data.columns:
        macd_signal_col = "MACD_Signal"

    if "MACD" in data.columns and macd_signal_col:

        macd_fig = go.Figure()

        macd_fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["MACD"],
                name="MACD",
                line=dict(color="#00c98d", width=2)
            )
        )

        macd_fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data[macd_signal_col],
                name="Sinyal",
                line=dict(color="#f05260", width=2)
            )
        )

        if "MACD_hist" in data.columns:
            macd_fig.add_trace(
                go.Bar(
                    x=data.index,
                    y=data["MACD_hist"],
                    name="Histogram",
                    opacity=0.5
                )
            )

        macd_fig.update_layout(
            title="MACD ve Sinyal Çizgisi",
            template="plotly_dark",
            height=350,
            paper_bgcolor="#080d18",
            plot_bgcolor="#080d18",
            hovermode="x unified",
            margin=dict(l=10, r=10, t=50, b=10)
        )

        st.plotly_chart(macd_fig, use_container_width=True)

    else:
        st.info("MACD sinyal verileri bulunamadı. indicators.py dosyasını kontrol et.")

    # 4. HACİM

    st.markdown("---")
    st.subheader("📊 İşlem Hacmi Analizi")

    if "Volume" in data.columns:

        volume_fig = go.Figure()

        volume_fig.add_trace(
            go.Bar(
                x=data.index,
                y=data["Volume"],
                name="İşlem Hacmi"
            )
        )

        if "VolumeAvg20" in data.columns:
            volume_fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data["VolumeAvg20"],
                    name="20 Günlük Ortalama",
                    line=dict(color="#f5b942", width=2)
                )
            )

        volume_fig.update_layout(
            title="İşlem Hacmi ve 20 Günlük Ortalama",
            template="plotly_dark",
            height=350,
            paper_bgcolor="#080d18",
            plot_bgcolor="#080d18",
            hovermode="x unified",
            margin=dict(l=10, r=10, t=50, b=10)
        )

        st.plotly_chart(volume_fig, use_container_width=True)

    # 5. EMA GRAFİĞİ

    st.markdown("---")
    st.subheader("📈 EMA Karşılaştırması")

    ema_columns = [
        ("Close", "Kapanış"),
        ("EMA20", "EMA 20"),
        ("EMA50", "EMA 50"),
        ("EMA200", "EMA 200")
    ]

    ema_fig = make_line_chart(
        data.tail(250),
        ema_columns,
        "Fiyat ve Üssel Hareketli Ortalamalar"
    )

    st.plotly_chart(ema_fig, use_container_width=True)

    # 6. DESTEK VE DİRENÇ

    st.markdown("---")
    st.subheader("🎯 Destek ve Direnç")

    support = get_value(last, "Support")
    resistance = get_value(last, "Resistance")

    d1, d2, d3 = st.columns(3)

    d1.metric(
        "Son fiyat",
        f"${price:,.2f}"
    )

    d2.metric(
        "Destek seviyesi",
        f"${support:,.2f}" if support is not None else "—"
    )

    d3.metric(
        "Direnç seviyesi",
        f"${resistance:,.2f}" if resistance is not None else "—"
    )

    if support is not None and resistance is not None and resistance > support:
        position = (price - support) / (resistance - support)
        position = max(0, min(1, position))

        st.write("Fiyatın destek ve direnç aralığındaki konumu")
        st.progress(position)
        st.caption(f"Aralık içindeki konum: %{position * 100:.1f}")

    # 7. TEKNİK KOŞULLAR

    st.markdown("---")
    st.subheader("🧠 Teknik Koşullar")

    score = result.get("score", 0)
    st.metric("Toplam teknik puan", f"{score}/6")

    for condition, passed in result.get("conditions", {}).items():
        if passed:
            st.success(f"✓ {condition}")
        else:
            st.warning(f"○ {condition}")

    # 8. FORMASYONLAR

    st.markdown("---")
    st.subheader("🕯️ Mum Formasyonları")

    if result.get("patterns"):
        for pattern in result["patterns"]:
            st.info(pattern)
    else:
        st.write("Tanınan bir formasyon bulunamadı.")

    # 9. ŞİRKET FİNANSALLARI

    st.markdown("---")
    st.title("🏢 Şirket Finansal Verileri")

    with st.spinner("Şirket finansalları yükleniyor..."):
        financials = load_financials(symbol)

    if financials:

        st.caption(
            financials.get("longName", symbol)
        )

        st.subheader("Şirketin büyüklüğü ve geliri")

        f1, f2, f3 = st.columns(3)

        f1.metric(
            "Piyasa Değeri",
            format_money(financials.get("marketCap"))
        )

        f2.metric(
            "Yıllık Gelir",
            format_money(financials.get("totalRevenue"))
        )

        f3.metric(
            "Brüt Kâr",
            format_money(financials.get("grossProfits"))
        )

        st.markdown("---")
        st.subheader("Kârlılık ve Borç Durumu")

        f4, f5, f6 = st.columns(3)

        f4.metric(
            "Net Kâr",
            format_money(financials.get("netIncomeToCommon"))
        )

        f5.metric(
            "Toplam Borç",
            format_money(financials.get("totalDebt"))
        )

        f6.metric(
            "Serbest Nakit Akışı",
            format_money(financials.get("freeCashflow"))
        )

        st.markdown("---")
        st.subheader("Finansal Oranlar")

        f7, f8, f9 = st.columns(3)

        f7.metric(
            "F/K Oranı",
            f"{financials.get('trailingPE'):,.2f}"
            if isinstance(financials.get("trailingPE"), (int, float))
            else "Veri yok"
        )

        f8.metric(
            "Kâr Marjı",
            format_percent(financials.get("profitMargins"))
        )

        f9.metric(
            "Özsermaye Kârlılığı",
            format_percent(financials.get("returnOnEquity"))
        )

        st.caption(
            "Finansal veriler Yahoo Finance üzerinden alınır. "
            "Bazı şirketlerde belirli veriler bulunmayabilir."
        )

    else:
        st.warning(
            "Şirket finansal verileri şu anda alınamadı."
        )

    st.markdown("---")

    st.info(
        "Teknik puan ve göstergeler geçmiş fiyat verilerinden hesaplanır. "
        "Bunlar tek başına alım veya satım sinyali değildir. "
        "Finansal veriler de şirketin gelecekteki performansını garanti etmez."
    )


# HABERLER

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
                    st.info("Yayıncı ayrıntılı özet sağlamamış.")

                if article["url"]:
                    st.markdown(
                        f"[Haberi kaynağında oku]({article['url']})"
                    )
    else:
        st.warning("Haber alınamadı.")


# HAM VERİLER

with tab4:

    st.subheader("Fiyat Geçmişi")

    st.dataframe(
        data.tail(100).sort_index(ascending=False),
        use_container_width=True
    )


# NASDAQ TARAMA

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
                f"İnceleniyor: {ticker} ({i + 1}/{len(scan_symbols)})"
            )

            try:
                stock_data = load_stock(ticker, "6mo", "1d")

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

            progress.progress((i + 1) / len(scan_symbols))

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


# ALT BİLGİ

st.markdown("---")

st.caption(
    f"WallMind AI · {datetime.now().strftime('%d.%m.%Y %H:%M')}"
)

st.caption(
    "Eğitim ve araştırma amaçlıdır. Yatırım tavsiyesi değildir."
)
