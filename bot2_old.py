import requests
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from config2 import BOT_TOKEN, WHITELIST

BASE_URL = "https://webapi.hisseplus.com/api/v1"

def get_price_from_depth(symbol):
    try:
        url = f"{BASE_URL}/derinlik"
        params = {"symbol": symbol}
        r = requests.get(url, params=params, timeout=10)

        if r.status_code != 200:
            return None

        data = r.json()

        bids = data.get("bids", [])
        asks = data.get("asks", [])

        if not bids or not asks:
            return None

        best_bid = float(bids[0][0])
        best_ask = float(asks[0][0])

        price = (best_bid + best_ask) / 2
        return round(price, 2)

    except Exception:
        return None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in WHITELIST:
        return

    keyboard = [["FİYAT"]]
    await update.message.reply_text(
        "📊 BIST Bot Aktif\n\nHisse kodu yaz (AKBNK gibi)",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in WHITELIST:
        return

    text = update.message.text.strip().upper()

    symbol = context.user_data.get("symbol")

    if text == "FİYAT":
        if not symbol:
            await update.message.reply_text("⚠️ Önce hisse kodu yaz")
            return

        price = get_price_from_depth(symbol)

        if price is None:
            await update.message.reply_text("❌ Fiyat alınamadı (API cevap vermiyor)")
            return

        await update.message.reply_text(
            f"💰 {symbol} Anlık Fiyat\n\n"
            f"{price} TL"
        )
        return

    if text.isalpha() and len(text) <= 6:
        context.user_data["symbol"] = text
        await update.message.reply_text(f"✅ {text} seçildi\nFiyat için: FİYAT")
        return

    await update.message.reply_text("❓ Anlaşılamadı")


def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot çalışıyor...")
    app.run_polling()


if __name__ == "__main__":
    main()
