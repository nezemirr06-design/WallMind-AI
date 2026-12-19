import streamlit as st
import pandas as pd
import yfinance as yf
from indicators import analyze

st.set_page_config(
    page_title="WallMind AI",
    page_icon="📈",
    layout="wide"
)

st.title("📈 WallMind AI")
st.caption("NASDAQ Eğitim ve Piyasa Araştırma Paneli")

st.warning(
    "Eğitim amaçlıdır. Gelecekteki fiyatları veya kârı garanti etmez. "
    "Alım-satım tavsiyesi üretmez."
)

@st.cache_data(ttl=3600)
def load_symbols():
    url = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"
    df = pd.read_csv(url, sep="|", on_bad_lines="skip")

    df = df.dropna(subset=["Symbol", "Security Name"])
    df = df[df["Symbol"] != "File Creation Time"]
    df = df[df["Test Issue"] == "N"]
    return df

@st.cache_data(ttl=900)
def load_news(symbol):
    try:
        news = yf.Ticker(symbol).news
        results = []

        for item in news[:5]:
            content = item.get("content", {})
            title = content.get("title")

            if title:
                results.append(title)

        return results
    except Exception:
        return []

st.subheader("🔎 Hisse Ara")

try:
    symbols = load_symbols()
    st.success(f"{len(symbols)} NASDAQ kaydı yüklendi.")
except Exception as e:
    st.error(f"Sembol listesi alınamadı: {e}")
    st.stop()

query = st.text_input(
    "Şirket adı veya sembol yaz",
    placeholder="NVIDIA veya NVDA"
).strip()

if query:
    matches = symbols[
        symbols["Symbol"].str.contains(query, case=False, na=False)
        | symbols["Security Name"].str.contains(query, case=False, na=False)
    ].head(50)

    if matches.empty:
        st.warning("Hisse bulunamadı.")
    else:
        options = {
            f"{row.Symbol} — {row['Security Name']}": row.Symbol
            for _, row in matches.iterrows()
        }

        selected = st.selectbox("Hisse seç", list(options.keys()))
        symbol = options[selected]

        if st.button("Hisseyi analiz et"):
            with st.spinner("Veriler inceleniyor..."):
                data = yf.Ticker(symbol).history(
                    period="1y",
                    interval="1d",
                    auto_adjust=True
                )

                if data.empty:
                    st.error("Veri bulunamadı.")
                    st.stop()

                result = analyze(data)

                if result is None:
                    st.error("Yeterli geçmiş veri bulunamadı.")
                    st.stop()

                st.subheader(f"{symbol} Teknik İncelemesi")
                st.metric("Son kapanış", f"${result['close']:.2f}")
                st.metric("RSI", f"{result['rsi']:.2f}")
                st.metric("Teknik gösterge sayısı", f"{result['score']}/5")

                st.write("**İncelenen teknik göstergeler**")
                for reason in result["reasons"]:
                    st.write("•", reason)

                st.write("**Tespit edilen mum formasyonları**")
                if result["patterns"]:
                    for pattern in result["patterns"]:
                        st.write("•", pattern)
                else:
                    st.write("Belirgin boğa formasyonu bulunamadı.")

                st.subheader("📰 Son Haber Başlıkları")
                news = load_news(symbol)

                if news:
                    for headline in news:
                        st.write("•", headline)
                else:
                    st.info("Haber başlığı alınamadı.")

                st.subheader("📊 Günlük Grafik")
                chart_data = data[["Close"]].copy()
                st.line_chart(chart_data)

                st.subheader("🕯️ Mum Grafiği")
                st.dataframe(data.tail(10), use_container_width=True)

                st.caption(
                    "Bu göstergeler geçmiş verileri açıklar; "
                    "gelecekte yükseliş garantisi değildir."
                )

st.divider()
st.subheader("🔍 Araştırma taraması")

if st.button("NASDAQ hisselerini tara"):
    sample = symbols["Symbol"].head(100).tolist()

    with st.spinner("İlk 100 sembol eğitim amaçlı inceleniyor..."):
        try:
            prices = yf.download(
                tickers=sample,
                period="6mo",
                interval="1d",
                group_by="ticker",
                auto_adjust=True,
                progress=False,
                threads=True
            )

            candidates = []

            for ticker in sample:
                try:
                    if ticker not in prices.columns.get_level_values(0):
                        continue

                    stock = prices[ticker].dropna()

                    result = analyze(stock)

                    if result and result["score"] >= 4:
                        candidates.append({
                            "Sembol": ticker,
                            "Teknik puan": result["score"],
                            "RSI": round(result["rsi"], 2),
                            "Formasyon": ", ".join(result["patterns"]) or "Yok",
                            "Gerekçeler": ", ".join(result["reasons"])
                        })

                except Exception:
                    continue

            if candidates:
                result_df = pd.DataFrame(candidates)
                result_df = result_df.sort_values(
                    "Teknik puan",
                    ascending=False
                ).head(4)

                st.dataframe(result_df, use_container_width=True)
            else:
                st.info("Bu taramada yeterli teknik koşulu sağlayan hisse bulunamadı.")

        except Exception as e:
            st.error(f"Tarama hatası: {e}")
