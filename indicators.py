import pandas as pd
import numpy as np


def add_indicators(df):
    """Teknik göstergeleri hesaplar."""

    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()

    # Fiyat ve hacim verileri
    close = out["Close"]
    high = out["High"]
    low = out["Low"]
    volume = out["Volume"]

    # Hareketli ortalamalar
    out["SMA20"] = close.rolling(20).mean()
    out["SMA50"] = close.rolling(50).mean()
    out["SMA200"] = close.rolling(200).mean()

    out["EMA9"] = close.ewm(span=9, adjust=False).mean()
    out["EMA20"] = close.ewm(span=20, adjust=False).mean()
    out["EMA50"] = close.ewm(span=50, adjust=False).mean()
    out["EMA200"] = close.ewm(span=200, adjust=False).mean()

    # RSI
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1/14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    out["RSI"] = 100 - (100 / (1 + rs))

    # MACD
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()

    out["MACD"] = ema12 - ema26
    out["MACD_Signal"] = out["MACD"].ewm(
        span=9, adjust=False
    ).mean()
    out["MACD_Hist"] = out["MACD"] - out["MACD_Signal"]

    # Bollinger Bands
    middle = close.rolling(20).mean()
    std = close.rolling(20).std()

    out["BB_Middle"] = middle
    out["BB_Upper"] = middle + (2 * std)
    out["BB_Lower"] = middle - (2 * std)

    # ATR
    previous_close = close.shift(1)

    tr = pd.concat([
        high - low,
        (high - previous_close).abs(),
        (low - previous_close).abs()
    ], axis=1).max(axis=1)

    out["ATR"] = tr.rolling(14).mean()

    # ADX
    up_move = high.diff()
    down_move = -low.diff()

    plus_dm = pd.Series(
        np.where(
            (up_move > down_move) & (up_move > 0),
            up_move, 0
        ), index=out.index
    )

    minus_dm = pd.Series(
        np.where(
            (down_move > up_move) & (down_move > 0),
            down_move, 0
        ), index=out.index
    )

    atr14 = tr.rolling(14).mean().replace(0, np.nan)

    plus_di = 100 * plus_dm.ewm(
        alpha=1/14, adjust=False
    ).mean() / atr14

    minus_di = 100 * minus_dm.ewm(
        alpha=1/14, adjust=False
    ).mean() / atr14

    dx = (
        (plus_di - minus_di).abs()
        / (plus_di + minus_di).replace(0, np.nan)
    ) * 100

    out["ADX"] = dx.ewm(
        alpha=1/14, adjust=False
    ).mean()

    out["PLUS_DI"] = plus_di
    out["MINUS_DI"] = minus_di

    # Hacim analizi
    out["VolumeAvg20"] = volume.rolling(20).mean()
    out["VolumeRatio"] = volume / out["VolumeAvg20"].replace(0, np.nan)

    # OBV
    direction = np.sign(close.diff()).fillna(0)
    out["OBV"] = (direction * volume).cumsum()

    # VWAP (günlük veride yaklaşık gösterge)
    typical_price = (high + low + close) / 3
    out["VWAP"] = (
        (typical_price * volume).rolling(20).sum()
        / volume.rolling(20).sum().replace(0, np.nan)
    )

    # Destek ve direnç
    out["Support"] = low.rolling(20).min()
    out["Resistance"] = high.rolling(20).max()

    return out


def detect_patterns(df):
    """Temel yükseliş mum formasyonlarını tespit eder."""

    patterns = []

    if df is None or len(df) < 3:
        return patterns

    last = df.iloc[-1]
    prev = df.iloc[-2]
    prev2 = df.iloc[-3]

    # Bullish Engulfing
    if (
        prev["Close"] < prev["Open"]
        and last["Close"] > last["Open"]
        and last["Open"] <= prev["Close"]
        and last["Close"] >= prev["Open"]
    ):
        patterns.append("Bullish Engulfing")

    # Hammer
    body = abs(last["Close"] - last["Open"])
    lower_shadow = min(last["Open"], last["Close"]) - last["Low"]
    upper_shadow = last["High"] - max(last["Open"], last["Close"])

    if body > 0 and lower_shadow >= body * 2 and upper_shadow <= body:
        patterns.append("Hammer")

    # Morning Star
    first_bearish = prev2["Close"] < prev2["Open"]
    middle_small = abs(prev["Close"] - prev["Open"]) < (
        abs(prev2["Close"] - prev2["Open"]) * 0.5
    )
    third_bullish = last["Close"] > last["Open"]

    if first_bearish and middle_small and third_bullish:
        if last["Close"] > (prev2["Open"] + prev2["Close"]) / 2:
            patterns.append("Morning Star")

    # Bullish Marubozu - yaklaşık tespit
    if (
        last["Close"] > last["Open"]
        and body > 0
        and upper_shadow <= body * 0.05
        and lower_shadow <= body * 0.05
    ):
        patterns.append("Bullish Marubozu")

    return patterns


def analyze(df):
    """Eğitim amaçlı teknik koşul değerlendirmesi."""

    if df is None or df.empty or len(df) < 50:
        return {
            "score": 0,
            "reasons": ["Yeterli veri bulunamadı."],
            "patterns": [],
            "conditions": {},
        }

    data = add_indicators(df)
    last = data.iloc[-1]

    conditions = {
        "Fiyat EMA20 üzerinde": last["Close"] > last["EMA20"],
        "EMA20, EMA50 üzerinde": last["EMA20"] > last["EMA50"],
        "MACD sinyal üzerinde": last["MACD"] > last["MACD_Signal"],
        "RSI 45–70 aralığında": 45 <= last["RSI"] <= 70,
        "Hacim ortalamanın üzerinde": (
            last["Volume"] > last["VolumeAvg20"]
        ),
        "ADX 20 üzerinde": last["ADX"] > 20,
    }

    score = sum(bool(value) for value in conditions.values())

    reasons = [
        name if passed else f"{name}: koşul sağlanmadı"
        for name, passed in conditions.items()
    ]

    return {
        "score": score,
        "reasons": reasons,
        "patterns": detect_patterns(data),
        "conditions": conditions,
    }
