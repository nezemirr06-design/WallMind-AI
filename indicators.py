import pandas as pd

def add_indicators(df):
    out = df.copy()

    close = out["Close"]
    out["EMA20"] = close.ewm(span=20, adjust=False).mean()
    out["EMA50"] = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1/14, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1/14, min_periods=14).mean()

    rs = avg_gain / avg_loss.replace(0, float("nan"))
    out["RSI"] = 100 - (100 / (1 + rs))

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()

    out["MACD"] = ema12 - ema26
    out["Signal"] = out["MACD"].ewm(span=9, adjust=False).mean()
    out["VolumeAvg20"] = out["Volume"].rolling(20).mean()

    return out


def detect_patterns(df):
    if len(df) < 3:
        return []

    patterns = []

    prev = df.iloc[-2]
    last = df.iloc[-1]
    before = df.iloc[-3]

    body = abs(last["Close"] - last["Open"])
    candle_range = last["High"] - last["Low"]
    lower_wick = min(last["Open"], last["Close"]) - last["Low"]
    upper_wick = last["High"] - max(last["Open"], last["Close"])

    if (
        prev["Close"] < prev["Open"]
        and last["Close"] > last["Open"]
        and last["Open"] <= prev["Close"]
        and last["Close"] >= prev["Open"]
    ):
        patterns.append("Bullish Engulfing")

    if (
        candle_range > 0
        and lower_wick >= body * 2
        and upper_wick <= body
    ):
        patterns.append("Hammer")

    if (
        before["Close"] < before["Open"]
        and abs(prev["Close"] - prev["Open"]) <
        abs(before["Close"] - before["Open"]) * 0.5
        and last["Close"] > last["Open"]
        and last["Close"] > (before["Open"] + before["Close"]) / 2
    ):
        patterns.append("Morning Star")

    if (
        candle_range > 0
        and body / candle_range > 0.85
        and last["Close"] > last["Open"]
    ):
        patterns.append("Bullish Marubozu")

    return patterns


def analyze(df):
    data = add_indicators(df)

    if len(data) < 55:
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

    if last["MACD"] > last["Signal"]:
        score += 1
        reasons.append("MACD sinyali olumlu")

    if 45 <= last["RSI"] <= 70:
        score += 1
        reasons.append("RSI dengeli bölgede")

    if (
        pd.notna(last["VolumeAvg20"])
        and last["Volume"] > last["VolumeAvg20"]
    ):
        score += 1
        reasons.append("Hacim 20 günlük ortalamanın üzerinde")

    patterns = detect_patterns(data)

    return {
        "score": score,
        "reasons": reasons,
        "patterns": patterns,
        "close": float(last["Close"]),
        "rsi": float(last["RSI"]),
        "macd": float(last["MACD"]),
    }
