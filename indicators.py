import pandas as pd

def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    close = out["Close"]
    out["EMA20"] = close.ewm(span=20, adjust=False).mean()
    out["EMA50"] = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, pd.NA)
    out["RSI"] = 100 - (100 / (1 + rs))

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    out["MACD"] = ema12 - ema26
    out["MACD_signal"] = out["MACD"].ewm(span=9, adjust=False).mean()
    out["VolumeAvg20"] = out["Volume"].rolling(20).mean()
    return out

def analyze(df: pd.DataFrame):
    if df is None or df.empty or len(df) < 55:
        return {"Durum": "Veri yetersiz", "Açıklama": "En az 55 günlük veri gerekli."}
    data = add_indicators(df).dropna()
    if data.empty:
        return {"Durum": "Veri yetersiz", "Açıklama": "Göstergeler hesaplanamadı."}
    last = data.iloc[-1]
    score = 0
    score += 1 if last["Close"] > last["EMA20"] else -1
    score += 1 if last["EMA20"] > last["EMA50"] else -1
    score += 1 if last["MACD"] > last["MACD_signal"] else -1
    score += 1 if 45 <= last["RSI"] <= 65 else 0
    if score >= 2:
        status = "İzle — olumlu teknik görünüm"
    elif score <= -2:
        status = "Dikkat — zayıf teknik görünüm"
    else:
        status = "Nötr — net sinyal yok"
    return {
        "Durum": status,
        "Kapanış ($)": round(float(last["Close"]), 2),
        "RSI": round(float(last["RSI"]), 1),
        "MACD": round(float(last["MACD"]), 3),
        "EMA20": round(float(last["EMA20"]), 2),
        "EMA50": round(float(last["EMA50"]), 2),
        "Teknik puan": int(score),
        "Açıklama": "Basit gösterge puanlaması; başarı garantisi yok."
    }
