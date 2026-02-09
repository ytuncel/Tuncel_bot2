import logging
import yfinance as yf
import pandas as pd
import asyncio
import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.trend import MACD, EMAIndicator, ADXIndicator
from ta.volatility import BollingerBands
from config2 import BOT_TOKEN, OWNER_ID
from datetime import time
from telegram import BotCommand
from ta.volatility import BollingerBands


logging.basicConfig(level=logging.WARNING)
CHAT_ID = 1359017568
GUCLU_ESIK = 55
INDIKATOR_SAYISI = 8
PUAN = 100 / INDIKATOR_SAYISI

TOKEN = os.getenv("BOT_TOKEN")



# ==========================
# YETKİ
# ==========================

def yetki_kontrol(update):
    return True


# ==========================
# ANALİZ MOTORU
# ==========================

def teknik_analiz(sembol):

    data = yf.download(sembol, period="1y", progress=False)

    if data.empty or len(data) < 200:
        return None

    close = data["Close"].squeeze()
    high = data["High"].squeeze()
    low = data["Low"].squeeze()
    volume = data["Volume"].squeeze()

    fiyat = round(close.iloc[-1], 2)
    pozitif = 0

    # =========================
    # RSI
    # =========================
    rsi = RSIIndicator(close=close, window=14).rsi().iloc[-1]
    rsi_p = rsi < 70
    if rsi_p:
        pozitif += 1

    # =========================
    # MACD
    # =========================
    macd = MACD(close=close).macd_diff().iloc[-1]
    macd_p = macd > 0
    if macd_p:
        pozitif += 1

    # =========================
    # EMA 20
    # =========================
    ema20 = EMAIndicator(close=close, window=20).ema_indicator().iloc[-1]
    ema20_p = fiyat > ema20
    if ema20_p:
        pozitif += 1

    # =========================
    # EMA 50
    # =========================
    ema50 = EMAIndicator(close=close, window=50).ema_indicator().iloc[-1]
    ema50_p = fiyat > ema50
    if ema50_p:
        pozitif += 1

    # =========================
    # EMA 200
    # =========================
    ema200 = EMAIndicator(close=close, window=200).ema_indicator().iloc[-1]
    ema200_p = fiyat > ema200
    if ema200_p:
        pozitif += 1

    # =========================
    # Bollinger Bands
    # =========================
    bb = BollingerBands(close=close, window=20, window_dev=2)
    bb_low = bb.bollinger_lband().iloc[-1]
    bb_p = fiyat <= bb_low * 1.02
    if bb_p:
        pozitif += 1

    # =========================
    # Stochastic
    # =========================
    stoch = StochasticOscillator(high=high, low=low, close=close)
    k = stoch.stoch()
    d = stoch.stoch_signal()

    if len(k) >= 2:
        stoch_p = (
            k.iloc[-1] < 30 and
            k.iloc[-2] < d.iloc[-2] and
            k.iloc[-1] > d.iloc[-1]
        )
    else:
        stoch_p = False

    if stoch_p:
        pozitif += 1

    # =========================
    # ADX
    # =========================
    adx = ADXIndicator(high=high, low=low, close=close).adx().iloc[-1]
    adx_p = adx > 20
    if adx_p:
        pozitif += 1

    # =========================
    # Hacim
    # =========================
    hacim_ort = volume.rolling(20).mean().iloc[-1]
    hacim_p = volume.iloc[-1] > hacim_ort
    if hacim_p:
        pozitif += 1

    # =========================
    # SKOR
    # =========================
    INDIKATOR_SAYISI = 9
    PUAN = 100 / INDIKATOR_SAYISI
    skor = round(pozitif * PUAN, 1)

    return {
        "fiyat": fiyat,
        "skor": skor,
        "pozitif": pozitif,

        "rsi": rsi,
        "macd": macd,

        "ema20": ema20,
        "ema50": ema50,
        "ema200": ema200,

        "bb": bb_p,
        "stoch": stoch_p,
        "adx": adx_p,
        "hacim": hacim_p
    }



# ==========================
# START
# ==========================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not yetki_kontrol(update):
        return

    await context.bot.set_my_commands([
        BotCommand("start", "Botu başlat"),
        BotCommand("hisse", "Tek hisse analiz et"),
        BotCommand("tarama", "BIST100 taraması yap")
    ])

    await update.message.reply_text("TUNCEL BOT 2 AKTİF 🚀")



# ==========================
# HİSSE
# ==========================
async def hisse(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not yetki_kontrol(update):
        return
    
    if not context.args:
        await update.message.reply_text("Lütfen sembol girin. Örn: /hisse AKBNK")
        return

    sembol = context.args[0].upper() + ".IS"

    await update.message.reply_text(f"{sembol} analiz ediliyor...")

    sonuc = teknik_analiz(sembol)

    if not sonuc:
        await update.message.reply_text("Veri alınamadı.")
        return

    # ✔ ✖ işaretleri
    def isaret(kosul):
        return "✔" if kosul else "✖"

    rsi_p = sonuc["rsi"] < 70
    macd_p = sonuc["macd"] > 0
    ema20_p = sonuc["fiyat"] > sonuc["ema20"]
    ema50_p = sonuc["fiyat"] > sonuc["ema50"]
    ema200_p = sonuc["fiyat"] > sonuc["ema200"]
    bb_p = sonuc["bb"]
    stoch_p = sonuc["stoch"]
    adx_p = sonuc["adx"]
    hacim_p = sonuc["hacim"]

    # Durum
    if sonuc["skor"] >= 70:
        durum = "🟢 GÜÇLÜ"
    elif sonuc["skor"] >= 50:
        durum = "🟡 POZİTİF"
    else:
        durum = "🔴 ZAYIF"

    # Otomatik yorum
    if sonuc["skor"] >= 60:
        yorum = "• Trend ve momentum göstergeleri senkronize şekilde yukarı yönlü."
    elif sonuc["skor"] >= 40:
        yorum = "• Karışık sinyaller mevcut, dikkatli izlenmeli."
    else:
        yorum = "• Teknik yapı zayıf, risk yüksek görünüyor."

    mesaj = f"""
╔══════════════════════════════╗
      {sembol} TEKNİK RAPOR
╚══════════════════════════════╝

Fiyat: {sonuc['fiyat']}

────────── İNDİKATÖRLER ──────────

RSI (14)      : {sonuc['rsi']:.2f}   {isaret(rsi_p)}
MACD          : {sonuc['macd']:.2f}   {isaret(macd_p)}
EMA20         : {isaret(ema20_p)}
EMA50         : {isaret(ema50_p)}
EMA200        : {isaret(ema200_p)}
Bollinger     : {isaret(bb_p)}
Stochastic    : {isaret(stoch_p)}
ADX           : {isaret(adx_p)}
Hacim         : {isaret(hacim_p)}

────────── SKOR ──────────

Pozitif Sinyal : {sonuc['pozitif']} / 8
Skor           : {sonuc['skor']} / 100
Durum          : {durum}

────────── YORUM ──────────

{yorum}

────────── RİSK NOTU ──────────
Teknik analiz olasılık üretir, kesinlik içermez.
Farklı zaman dilimleriyle birlikte değerlendirilmelidir.
"""

    await update.message.reply_text(mesaj)


# ==========================
# BIST100
# ==========================

BIST100 = [
    "SISE.IS","AKBNK.IS","TUPRS.IS","ASELS.IS","THYAO.IS",
    "KCHOL.IS","GARAN.IS","ISCTR.IS","EREGL.IS","SAHOL.IS",
    "YKBNK.IS","BIMAS.IS","PGSUS.IS","FROTO.IS","TOASO.IS",
    "PETKM.IS","SASA.IS","HEKTS.IS","ALARK.IS"
]


def bist100_tarama_metin():

    bulunanlar = []

    for sembol in BIST100:
        sonuc = teknik_analiz(sembol)
        if sonuc and sonuc["skor"] >= GUCLU_ESIK:
            bulunanlar.append((sembol.replace(".IS",""), sonuc["skor"]))

    if not bulunanlar:
        return "Kriteri sağlayan hisse bulunamadı."

    bulunanlar.sort(key=lambda x: x[1], reverse=True)

    mesaj = "BIST100 TARAMA (Skor ≥ 55)\n\n"
    mesaj += "Hisse    Skor\n"
    mesaj += "----------------\n"

    for h, s in bulunanlar:
        mesaj += f"{h:<8} {s}\n"

    mesaj += f"\nToplam {len(bulunanlar)} hisse kriteri sağladı."

    return mesaj


async def tarama(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not yetki_kontrol(update):
        return

    await update.message.reply_text("BIST100 taranıyor... ⏳")

    mesaj = bist100_tarama_metin()
    await update.message.reply_text(mesaj)


# ==========================
# GÜNLÜK RAPOR (19:05)
# ==========================

async def gunluk_rapor(context: ContextTypes.DEFAULT_TYPE):
    sonuc = bist100_tarama_metin()

    if not sonuc:
        await context.bot.send_message(
            chat_id=OWNER_ID,
            text="Bugün kriteri sağlayan hisse yok."
        )
        return

    mesaj = f"""
📊 GÜNLÜK BIST100 RAPORU

{sonuc}
"""

    await context.bot.send_message(
        chat_id=OWNER_ID,
        text=mesaj
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print(update.effective_chat.id)
    await update.message.reply_text("Bot aktif")

# ==========================
# MAIN
# ==========================
from datetime import time
import pytz

def main():
    print("TUNCEL BOT 2 ÇALIŞIYOR 🚀")

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # Komutları Telegram menüsüne ekle
    async def setup_commands(app):
        await app.bot.set_my_commands([
            BotCommand("start", "Botu başlat"),
            BotCommand("hisse", "Tek hisse analiz et"),
            BotCommand("tarama", "BIST100 taraması yap")
        ])

    app.post_init = setup_commands

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("hisse", hisse))
    app.add_handler(CommandHandler("tarama", tarama))

    # TÜRKİYE SAAT DİLİMİ
    tz = pytz.timezone("Europe/Istanbul")

    # 19:05 günlük rapor
    rapor_saati = time(hour=19, minute=5, tzinfo=tz)

    app.job_queue.run_daily(
        gunluk_rapor,
        time=rapor_saati,
        name="gunluk_rapor"
    )

    app.run_polling()




if __name__ == "__main__":
    main()
