# TEKNİK ANALİZ

with tab2:

    st.subheader("🧠 WALLMIND AI | Detaylı Teknik Analiz")

    # GÖSTERGE DEĞERLERİ

    st.markdown("## 1. Teknik Gösterge Değerleri")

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
            elif column in ["VWAP", "EMA20", "EMA50",
                            "EMA200", "Support", "Resistance",
                            "ATR"]:
                text_value = f"${value:,.2f}"
            else:
                text_value = f"{value:,.2f}"

            cols[j].metric(label, text_value)

    st.markdown("---")

    # RSI GRAFİĞİ

    st.markdown("## 2. RSI Analizi")
    st.caption("RSI, fiyat hareketlerinin momentumunu ölçer.")

    if "RSI" in data.columns:

        rsi_fig = go.Figure()

        rsi_fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["RSI"],
                name="RSI",
                line=dict(color="#38bdf8", width=2)
            )
        )

        rsi_fig.add_hline(
            y=70,
            line_dash="dash",
            line_color="#f05260",
            annotation_text="70 - Aşırı alım referansı"
        )

        rsi_fig.add_hline(
            y=30,
            line_dash="dash",
            line_color="#00c98d",
            annotation_text="30 - Aşırı satım referansı"
        )

        rsi_fig.add_hline(
            y=50,
            line_dash="dot",
            line_color="#9ca3af"
        )

        rsi_fig.update_layout(
            template="plotly_dark",
            height=350,
            paper_bgcolor="#080d18",
            plot_bgcolor="#080d18",
            yaxis=dict(range=[0, 100]),
            margin=dict(l=15, r=15, t=30, b=20)
        )

        st.plotly_chart(rsi_fig, use_container_width=True)

        rsi_value = get_value(last, "RSI")

        if rsi_value is not None:
            if rsi_value >= 70:
                st.warning(
                    f"RSI {rsi_value:.2f}: 70 üzerinde. "
                    "Aşırı alım bölgesi olarak yorumlanabilir."
                )
            elif rsi_value <= 30:
                st.warning(
                    f"RSI {rsi_value:.2f}: 30 altında. "
                    "Aşırı satım bölgesi olarak yorumlanabilir."
                )
            elif rsi_value >= 50:
                st.info(
                    f"RSI {rsi_value:.2f}: Momentum 50 seviyesinin üzerinde."
                )
            else:
                st.info(
                    f"RSI {rsi_value:.2f}: Momentum 50 seviyesinin altında."
                )

    st.caption(
        "RSI tek başına fiyatın yönünü veya gelecekteki hareketini garanti etmez."
    )

    st.markdown("---")

    # MACD GRAFİĞİ

    st.markdown("## 3. MACD Analizi")
    st.caption(
        "MACD, hareketli ortalamalar üzerinden momentum değişimini inceler."
    )

    macd_signal_col = next(
        (
            col for col in ["MACD_signal", "MACD_Signal"]
            if col in data.columns
        ),
        None
    )

    macd_hist_col = next(
        (
            col for col in ["MACD_hist", "MACD_Hist"]
            if col in data.columns
        ),
        None
    )

    if macd_signal_col:

        macd_fig = go.Figure()

        macd_fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["MACD"],
                name="MACD",
                line=dict(color="#38bdf8", width=2)
            )
        )

        macd_fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data[macd_signal_col],
                name="Sinyal",
                line=dict(color="#f59e0b", width=2)
            )
        )

        if macd_hist_col:
            hist_colors = [
                "#00c98d" if value >= 0 else "#f05260"
                for value in data[macd_hist_col].fillna(0)
            ]

            macd_fig.add_trace(
                go.Bar(
                    x=data.index,
                    y=data[macd_hist_col],
                    name="Histogram",
                    marker_color=hist_colors
                )
            )

        macd_fig.update_layout(
            template="plotly_dark",
            height=400,
            paper_bgcolor="#080d18",
            plot_bgcolor="#080d18",
            hovermode="x unified",
            margin=dict(l=15, r=15, t=30, b=20)
        )

        st.plotly_chart(macd_fig, use_container_width=True)

        macd_value = get_value(last, "MACD")
        signal_value = get_value(last, macd_signal_col)

        if macd_value is not None and signal_value is not None:
            if macd_value > signal_value:
                st.success(
                    "MACD, sinyal çizgisinin üzerinde."
                )
            else:
                st.warning(
                    "MACD, sinyal çizgisinin altında."
                )
    else:
        st.info(
            "MACD sinyal sütunu bulunamadı. "
            "indicators.py dosyasındaki sütun adını kontrol et."
        )

    st.markdown("---")

    # HACİM ANALİZİ

    st.markdown("## 4. İşlem Hacmi Analizi")

    volume_fig = go.Figure()

    volume_colors = [
        "#00c98d" if close >= open_price else "#f05260"
        for close, open_price in zip(
            data["Close"], data["Open"]
        )
    ]

    volume_fig.add_trace(
        go.Bar(
            x=data.index,
            y=data["Volume"],
            name="İşlem Hacmi",
            marker_color=volume_colors
        )
    )

    if "VolumeAvg20" in data.columns:
        volume_fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["VolumeAvg20"],
                name="20 Dönem Ortalama",
                line=dict(color="#f59e0b", width=2)
            )
        )

    volume_fig.update_layout(
        template="plotly_dark",
        height=350,
        paper_bgcolor="#080d18",
        plot_bgcolor="#080d18",
        hovermode="x unified",
        margin=dict(l=15, r=15, t=30, b=20)
    )

    st.plotly_chart(volume_fig, use_container_width=True)

    volume_value = get_value(last, "Volume")
    volume_average = get_value(last, "VolumeAvg20")

    if volume_value is not None and volume_average is not None:
        if volume_value > volume_average:
            st.success("Son hacim, 20 dönemlik ortalamanın üzerinde.")
        else:
            st.info("Son hacim, 20 dönemlik ortalamanın altında.")

    st.markdown("---")

    # DESTEK VE DİRENÇ

    st.markdown("## 5. Destek ve Direnç")

    support = get_value(last, "Support")
    resistance = get_value(last, "Resistance")

    a, b = st.columns(2)

    with a:
        st.metric(
            "Destek seviyesi",
            f"${support:,.2f}" if support is not None else "—"
        )

    with b:
        st.metric(
            "Direnç seviyesi",
            f"${resistance:,.2f}" if resistance is not None else "—"
        )

    if support is not None and resistance is not None:
        if resistance > support:
            position = (
                (price - support) /
                (resistance - support) * 100
            )

            st.progress(max(0.0, min(1.0, position)) if pd.notna(position) else 0.0)

            st.caption(
                "Gösterge, fiyatın hesaplanan destek-dirence göre konumunu gösterir."
            )

    st.caption(
        "Destek ve direnç seviyeleri geçmiş fiyat verilerinden hesaplanır; "
        "kesin dönüş noktaları değildir."
    )

    st.markdown("---")

    # EMA ANALİZİ

    st.markdown("## 6. Hareketli Ortalamalar")

    ema_fig = go.Figure()

    ema_fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["Close"],
            name="Fiyat",
            line=dict(color="white", width=2)
        )
    )

    for column, color in [
        ("EMA20", "#38bdf8"),
        ("EMA50", "#f59e0b"),
        ("EMA200", "#c084fc")
    ]:
        if column in data.columns:
            ema_fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data[column],
                    name=column,
                    line=dict(color=color, width=1.5)
                )
            )

    ema_fig.update_layout(
        template="plotly_dark",
        height=400,
        paper_bgcolor="#080d18",
        plot_bgcolor="#080d18",
        hovermode="x unified",
        margin=dict(l=15, r=15, t=30, b=20)
    )

    st.plotly_chart(ema_fig, use_container_width=True)

    st.markdown("---")

    # TEKNİK KOŞULLAR

    st.markdown("## 7. Altı Teknik Koşul")

    st.metric(
        "Gerçekleşen koşul",
        f"{result.get('score', 0)}/6"
    )

    for condition, passed in result.get("conditions", {}).items():
        if passed:
            st.success(f"✓ {condition}")
        else:
            st.warning(f"○ {condition}")

    st.markdown("---")

    # MUM FORmasyonLARI

    st.markdown("## 8. Mum Formasyonları")

    if result.get("patterns"):
        for pattern in result["patterns"]:
            st.info(pattern)
    else:
        st.write("Tanınan bir formasyon bulunamadı.")

    st.markdown("---")

    # ŞİRKET FİNANSALLARI

    st.markdown("## 9. Şirket Finansalları")

    @st.cache_data(ttl=3600)
    def load_fundamentals(ticker):
        try:
            return yf.Ticker(ticker).get_info()
        except Exception:
            return {}

    with st.spinner("Şirket finansalları yükleniyor..."):
        info = load_fundamentals(symbol)

    def format_money(value):
        if value is None:
            return "Veri yok"

        try:
            value = float(value)

            if pd.isna(value):
                return "Veri yok"

            if abs(value) >= 1_000_000_000:
                return f"${value / 1_000_000_000:,.2f} milyar"

            if abs(value) >= 1_000_000:
                return f"${value / 1_000_000:,.2f} milyon"

            return f"${value:,.2f}"

        except (TypeError, ValueError):
            return "Veri yok"

    def format_percent(value):
        if value is None:
            return "Veri yok"

        try:
            value = float(value)

            if pd.isna(value):
                return "Veri yok"

            return f"{value * 100:.2f}%"

        except (TypeError, ValueError):
            return "Veri yok"

    f1, f2, f3 = st.columns(3)

    f1.metric(
        "Piyasa değeri",
        format_money(info.get("marketCap"))
    )

    f2.metric(
        "Yıllık gelir",
        format_money(info.get("totalRevenue"))
    )

    f3.metric(
        "Brüt kâr",
        format_money(info.get("grossProfits"))
    )

    f4, f5, f6 = st.columns(3)

    f4.metric(
        "Net kâr",
        format_money(info.get("netIncomeToCommon"))
    )

    f5.metric(
        "Toplam borç",
        format_money(info.get("totalDebt"))
    )

    f6.metric(
        "Serbest nakit akışı",
        format_money(info.get("freeCashflow"))
    )

    f7, f8, f9 = st.columns(3)

    f7.metric(
        "Fiyat / Kazanç (P/E)",
        f"{info.get('trailingPE'):,.2f}"
        if isinstance(info.get("trailingPE"), (int, float))
        else "Veri yok"
    )

    f8.metric(
        "Kâr marjı",
        format_percent(info.get("profitMargins"))
    )

    f9.metric(
        "Özkaynak kârlılığı",
        format_percent(info.get("returnOnEquity"))
    )

    st.caption(
        "Finansal veriler Yahoo Finance üzerinden alınır. "
        "Bazı şirketlerde bilgiler eksik veya gecikmeli olabilir."
    )

    st.info(
        "Bu göstergeler eğitim ve araştırma amaçlıdır. "
        "Tek başına alım veya satım kararı oluşturmaz."
    )
