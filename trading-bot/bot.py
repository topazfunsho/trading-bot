from binance.client import Client # type: ignore
import pandas as pd # type: ignore
import ta # type: ignore
import requests # type: ignore
from dotenv import load_dotenv # type: ignore
import os
import time


load_dotenv()

API_KEY = os.getenv("API_KEY")
API_SECRET = os.getenv("API_SECRET")


TELEGRAM_TOKEN = os.getenv("TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

client = Client(API_KEY, API_SECRET)

symbols = ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
interval = Client.KLINE_INTERVAL_1HOUR

last_signals = {symbol: "HOLD" for symbol in symbols}

# Telegram polling setup
TELEGRAM_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/"
offset = None  # To track messages we already read

bot_running = False

def send_telegram(message):
    requests.post(f"{TELEGRAM_URL}sendMessage", data={"chat_id": CHAT_ID, "text": message})

def check_telegram_commands():
    global offset, bot_running
    url = f"{TELEGRAM_URL}getUpdates?timeout=10"
    if offset:
        url += f"&offset={offset}"
    res = requests.get(url).json()
    for update in res.get("result", []):
        offset = update["update_id"] + 1
        text = update["message"]["text"].lower()
        if text == "start":
            bot_running = True
            send_telegram("Bot started ✅")
        elif text == "stop":
            bot_running = False
            send_telegram("Bot stopped ⏹️")
            
            
def get_indicators(symbol, interval):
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
    return df

def analyze_symbol(symbol, interval):
    df_1h = get_indicators(symbol, Client.KLINE_INTERVAL_1HOUR)
    df_15m = get_indicators(symbol, Client.KLINE_INTERVAL_15MINUTE)
    latest_1h = df_1h.iloc[-1]
    latest_15m = df_15m.iloc[-1]
    signal = "HOLD"

    if latest_1h["ema20"] > latest_1h["ema50"]:
        if latest_15m["ema20"] > latest_15m["ema50"] and latest_15m["rsi"] < 40 and latest_15m["macd"] > latest_15m["macd_signal"]:
            signal = "BUY"
    elif latest_1h["ema20"] < latest_1h["ema50"]:
        if latest_15m["ema20"] < latest_15m["ema50"] and latest_15m["rsi"] > 60 and latest_15m["macd"] < latest_15m["macd_signal"]:
            signal = "SELL"

    if signal != last_signals[symbol] and signal != "HOLD":
        msg = f"{symbol}\nPrice: {latest_15m['close']:.2f}\nSignal: {signal}"
        send_telegram(msg)
        last_signals[symbol] = signal
        send_telegram(msg)
        last_signals[symbol] = signal



while True:
    check_telegram_commands()  # Check for /start or /stop

    if bot_running:
        for sym in symbols:
            analyze_symbol(sym, interval)

    time.sleep(60)