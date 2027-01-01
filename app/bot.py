from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes
from app.config import TELEGRAM_BOT_TOKEN, DASHBOARD_URL

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("Открыть панель управления", url=DASHBOARD_URL)],
        [InlineKeyboardButton("Статус системы", callback_data="status")]
    ]
    await update.message.reply_text(
        "TEOLA OUTREACH\\n\\nВаш помощник по организации поиска клиентов.\\n"
        "На первом этапе доступны панель и тестовые настройки. "
        "Автоматический сбор и отправка сообщений пока не подключены.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start — главное меню\\n"
        "/status — состояние приложения\\n"
        "/help — эта справка"
    )

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Система запущена.\\n"
        "Поиск и отправка пока не активированы: сначала подключим разрешённые источники данных."
    )

def run_bot():
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN. Скопируйте .env.example в .env и добавьте токен.")
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    print("Telegram bot started. Press Ctrl+C to stop.")
    app.run_polling()
