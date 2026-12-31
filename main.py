import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from telegram import BotCommand
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

HELP = """Oraindus AI — commands
/start - Start the assistant
/help - Show commands
/learn - Trading and AI learning topics
/market - Market education and overview
/analyze - Learn how to analyse a chart
/risk - Risk-management education
/glossary - Trading terminology
/about - About Oraindus AI

Send a question in ordinary text to get started."""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to Oraindus AI. I can help you learn about AI, markets, "
        "charts and risk management. I provide educational information, "
        "not personal financial advice. Send /help to see commands."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP)

async def learn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Learning centre: AI basics, forex, stocks, crypto, chart reading, "
        "technical indicators and risk management. Ask about any topic."
    )

async def market(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Live market data is not connected yet. I won't invent prices or signals."
    )

async def analyze(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Chart analysis module is being prepared. Ask about candlesticks, "
        "trendlines, support, resistance or indicators."
    )

async def risk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Risk management means understanding uncertainty, avoiding borrowed "
        "money and never risking money you cannot afford to lose. No strategy guarantees profit."
    )

async def glossary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Spread = difference between bid and ask; volatility = how much prices move; "
        "liquidity = ease of trading; trend = general direction; leverage = exposure "
        "larger than the funds committed."
    )

async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Oraindus AI is an AI and market-learning assistant. Content is educational."
    )

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "I received your message. The AI conversation engine is the next integration. "
        "For now, try /learn, /market or /help."
    )

telegram_app = Application.builder().token(TOKEN).build() if TOKEN else None
if telegram_app:
    telegram_app.add_handler(CommandHandler("start", start))
    telegram_app.add_handler(CommandHandler("help", help_command))
    telegram_app.add_handler(CommandHandler("learn", learn))
    telegram_app.add_handler(CommandHandler("market", market))
    telegram_app.add_handler(CommandHandler("analyze", analyze))
    telegram_app.add_handler(CommandHandler("risk", risk))
    telegram_app.add_handler(CommandHandler("glossary", glossary))
    telegram_app.add_handler(CommandHandler("about", about))
    telegram_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))

@asynccontextmanager
async def lifespan(app: FastAPI):
    if telegram_app:
        await telegram_app.initialize()
        await telegram_app.start()
        await telegram_app.bot.set_my_commands([
            BotCommand("start", "Start Oraindus AI"),
            BotCommand("help", "Show available commands"),
            BotCommand("learn", "Learn AI and trading"),
            BotCommand("market", "Market education and overview"),
            BotCommand("analyze", "Learn chart analysis"),
            BotCommand("risk", "Risk-management education"),
            BotCommand("glossary", "Trading terminology"),
            BotCommand("about", "About Oraindus AI"),
        ])
        await telegram_app.updater.start_polling(drop_pending_updates=True)
    else:
        logging.warning("TELEGRAM_BOT_TOKEN is not configured; bot polling is disabled.")
    yield
    if telegram_app:
        await telegram_app.updater.stop()
        await telegram_app.stop()
        await telegram_app.shutdown()

app = FastAPI(title="Oraindus AI", lifespan=lifespan)

@app.get("/")
async def health():
    return {"status": "running", "service": "Oraindus AI"}
