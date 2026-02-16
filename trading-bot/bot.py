from binance.client import Client # type: ignore
import pandas as pd # type: ignore
import ta # type: ignore
import requests # type: ignore
from dotenv import load_dotenv # type: ignore
import os


load_dotenv()

API_KEY = os.getenv("API_KEY")
API_SECRET = os.getenv("API_SECRET")


TELEGRAM_TOKEN = os.getenv("TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

client = Client(API_KEY, API_SECRET)

symbols = ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
interval = Client.KLINE_INTERVAL_1HOUR

last_signals = {symbol: "HOLD" for symbol in symbols}
def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message}
    requests.post(url, data=payload)

def analyze_symbol(symbol):
    klines = client.get_klines(symbol=symbol, interval=interval, limit=200)

    df = pd.DataFrame(klines, columns=[
        "time","open","high","low","close","volume",
        "close_time","qav","num_trades",
        "taker_base_vol","taker_quote_vol","ignore"
    ])

    df["close"] = df["close"].astype(float)

    df["ema20"] = ta.trend.EMAIndicator(df["close"], window=20).ema_indicator()
    df["ema50"] = ta.trend.EMAIndicator(df["close"], window=50).ema_indicator()
    df["rsi"] = ta.momentum.RSIIndicator(df["close"], window=14).rsi()
    
    macd = ta.trend.MACD(df["close"])
    df["macd"] = macd.macd()
    df["macd_signal"] = macd.macd_signal()

    latest = df.iloc[-1]
    signal = "HOLD"

    if latest["rsi"] < 40 and latest["ema20"] > latest["ema50"] and latest["macd"] > latest["macd_signal"]:
        signal = "BUY"
    elif latest["rsi"] > 60 and latest["ema20"] < latest["ema50"] and latest["macd"] < latest["macd_signal"]:
        signal = "SELL"

    if signal != last_signals[symbol] and signal != "HOLD":
        msg = (
            f"{symbol}\n"
            f"Price: {latest['close']:.2f}\n"
            f"RSI: {latest['rsi']:.2f}\n"
            f"EMA20: {latest['ema20']:.2f}\n"
            f"EMA50: {latest['ema50']:.2f}\n"
            f"MACD: {latest['macd']:.4f}\n"
            f"Signal: {signal}"
        )    
        print(msg)
        send_telegram(msg)
        last_signals[symbol] = signal



for sym in symbols:
    analyze_symbol(sym)