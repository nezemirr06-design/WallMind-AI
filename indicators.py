import pandas as pd


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    close = out["Close"]

    out["EMA20"] = close.ewm(span=20, adjust=False).mean()
    out["EMA50"] = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()

    rs = gain / loss.replace(0, float("nan"))
    out["RSI"] = 100 - (100 / (1 + rs))
    out.loc[(loss == 0) & (gain > 0), "RSI"] = 100
    out.loc[(loss == 0) & (gain == 0), "RSI"] = 50

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()

    out["MACD"] = ema12 - ema26
    out["MACD_signal"] = out["MACD"].ewm(
        span=9, adjust=False
    ).mean()

    out["VolumeAvg20"] = out["Volume"].rolling(20).mean()

    return out


def analyze(df: pd.DataFrame):
    if df is None or df.empty or len(df) < 55:
        return None

    data = add_indicators(df).dropna()

    if data.empty:
        return None

    last = data.iloc[-1]

    score = 0
    reasons = []

    if last["Close"] > last["EMA20"]:
        score += 1
        reasons.append("Fiyat EMA20 üzerinde")

    if last["EMA20"] > last["EMA50"]:
        score += 1
        reasons.append("EMA20, EMA50 üzerinde")

    if last["MACD"] > last["MACD_signal"]:
        score += 1
        reasons.append("MACD olumlu")

    if 45 <= last["RSI"] <= 65:
        score += 1
        reasons.append("RSI dengeli")

    if last["Volume"] > last["VolumeAvg20"]:
        score += 1
        reasons.append("Hacim ortalamanın üzerinde")

    if score >= 4:
        status = "AL ADAYI"
    elif score >= 2:
        status = "NÖTR"
    else:
        status = "ELE"

    return {
        "Durum": status,
        "Kapanış ($)": round(float(last["Close"]), 2),
        "RSI": round(float(last["RSI"]), 1),
        "MACD": round(float(last["MACD"]), 3),
        "EMA20": round(float(last["EMA20"]), 2),
        "EMA50": round(float(last["EMA50"]), 2),
        "Teknik puan": score,
        "Neden": ", ".join(reasons) if reasons else "Olumlu koşul yok"
    }
