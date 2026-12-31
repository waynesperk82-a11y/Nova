import os
import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from telegram import BotCommand, Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("oraindus")
# Telegram API URLs contain the bot token; never log HTTP request URLs.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

SYSTEM_PROMPT = """You are Oraindus AI, a clear, friendly learning assistant focused on
artificial intelligence, technology, financial markets and chart literacy.

Teach concepts step by step, define jargon, and use simple examples. Ask a brief
clarifying question when a request is unclear. Be honest about uncertainty.
You do not have a live market-data feed: never invent current prices, breaking
news, chart values, or claim to have checked a market. Explain that live data
is not connected when asked for current conditions.

Keep all market content educational. Do not tell the user what to buy, sell,
hold, trade, or which account/broker to use. Do not create personalized trade
signals, entry/exit instructions, leverage plans, or profit guarantees. Explain
risk, uncertainty, and the difference between learning examples and real markets.
If asked for a prediction, describe multiple possible scenarios and the limits
of prediction rather than presenting certainty.

For AI topics, explain ideas accurately and offer beginner-friendly next steps.
Use concise headings or bullets when helpful. Avoid repetitive generic replies.
"""

HELP = """🤖 Oraindus AI — your learning assistant

/start — Welcome and introduction
/help — Show this command guide
/learn [topic] — Learn AI and market concepts
/market [topic] — Understand markets and market terminology
/analyze [topic] — Learn how chart analysis works
/risk — Understand risk and uncertainty
/glossary [term] — Explain a market or AI term
/about — What Oraindus AI can do

You can also type a normal question, such as:
• What is machine learning?
• Explain support and resistance.
• What does volatility mean?
• How do candlesticks work?

Note: Live market prices and personal trading recommendations are not provided.
"""

def question_from_args(context: ContextTypes.DEFAULT_TYPE, default: str) -> str:
    return " ".join(context.args).strip() or default

async def ask_oraindus(question: str) -> str:
    if not OPENAI_API_KEY:
        return (
            "The AI conversation engine isn't connected yet. I can still help with "
            "the built-in learning commands. To enable natural conversations, the "
            "service owner needs to add OPENAI_API_KEY to the Render environment.\n\n"
            "Try /help to see the available learning topics."
        )

    try:
        async with httpx.AsyncClient(timeout=35.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/responses",
                headers={
                    "Authorization": f"Bearer {OPENAI_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": OPENAI_MODEL,
                    "instructions": SYSTEM_PROMPT,
                    "input": question,
                    "max_output_tokens": 650,
                },
            )
            response.raise_for_status()
            data = response.json()

        pieces = []
        for item in data.get("output", []):
            if item.get("type") == "message":
                for part in item.get("content", []):
                    if part.get("type") == "output_text" and part.get("text"):
                        pieces.append(part["text"])
        answer = "\n".join(pieces).strip()
        return answer or "I couldn't form an answer just now. Please try asking in a different way."
    except httpx.HTTPStatusError as exc:
        logger.error("AI API returned HTTP %s", exc.response.status_code)
        if exc.response.status_code == 401:
            return "The AI service key was rejected. Please check OPENAI_API_KEY in Render."
        if exc.response.status_code == 429:
            return "The AI service is temporarily rate-limited or out of quota. Please try again later."
        return "The AI service is temporarily unavailable. Please try again shortly."
    except Exception:
        logger.exception("AI response failed")
        return "Something went wrong while I was preparing that answer. Please try again."

async def send_answer(update: Update, question: str):
    if update.message:
        await update.message.reply_text("Thinking…")
        answer = await ask_oraindus(question)
        # Telegram messages have a 4096-character limit.
        for start in range(0, len(answer), 3900):
            await update.message.reply_text(answer[start:start + 3900])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to Oraindus AI! 👋\n\n"
        "I'm here to help you understand AI, technology, markets, charts and risk "
        "concepts in clear language. You can ask normal questions or use /help "
        "to explore the commands.\n\n"
        "Market content is educational: I don't provide personal trading advice, "
        "and live market data isn't connected yet."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP)

async def learn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    topic = question_from_args(
        context,
        "Create a beginner-friendly learning guide to AI and financial-market concepts. "
        "Start with the foundations and suggest a sensible learning order."
    )
    await send_answer(update, f"Teach me about: {topic}")

async def market(update: Update, context: ContextTypes.DEFAULT_TYPE):
    topic = question_from_args(
        context,
        "Explain what financial markets are, the main market types, what moves prices, "
        "and how to read market information responsibly. State that no live data is connected."
    )
    await send_answer(update, f"Explain this market-education topic: {topic}. Do not claim live data.")

async def analyze(update: Update, context: ContextTypes.DEFAULT_TYPE):
    topic = question_from_args(
        context,
        "Teach me a beginner-friendly framework for understanding a chart, including "
        "timeframes, trend, support and resistance, volume, and common limitations. "
        "Do not give a trade signal."
    )
    await send_answer(update, f"Teach chart analysis as education: {topic}")

async def risk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_answer(
        update,
        "Explain risk management in financial markets for a beginner. Cover uncertainty, "
        "losses, diversification as a concept, leverage risks, emotional decisions, "
        "and why no strategy guarantees profit. Do not give a personal trading plan."
    )

async def glossary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    term = question_from_args(
        context,
        "Give me a useful beginner glossary of 10 common AI and financial-market terms."
    )
    await send_answer(update, f"Define this term or set of terms clearly, with a simple example: {term}")

async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Oraindus AI is a learning assistant for artificial intelligence, emerging "
        "technology and financial-market literacy. It can explain concepts and help "
        "you study. Live market feeds are not connected, and it does not provide "
        "personal buy/sell recommendations or execute trades."
    )

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    question = (update.message.text or "").strip()
    if question:
        await send_answer(update, question)

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.exception("Telegram update failed", exc_info=context.error)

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
    telegram_app.add_error_handler(error_handler)

@asynccontextmanager
async def lifespan(app: FastAPI):
    if telegram_app:
        await telegram_app.initialize()
        await telegram_app.start()
        await telegram_app.bot.set_my_commands([
            BotCommand("start", "Start Oraindus AI"),
            BotCommand("help", "Show commands"),
            BotCommand("learn", "Learn AI and market concepts"),
            BotCommand("market", "Understand financial markets"),
            BotCommand("analyze", "Learn chart analysis"),
            BotCommand("risk", "Understand risk and uncertainty"),
            BotCommand("glossary", "Explain a term"),
            BotCommand("about", "About Oraindus AI"),
        ])
        await telegram_app.updater.start_polling(drop_pending_updates=True)
        logger.info("Oraindus Telegram polling started")
    else:
        logger.warning("TELEGRAM_BOT_TOKEN is not configured; bot polling is disabled.")
    yield
    if telegram_app:
        if telegram_app.updater and telegram_app.updater.running:
            await telegram_app.updater.stop()
        await telegram_app.stop()
        await telegram_app.shutdown()

app = FastAPI(title="Oraindus AI", lifespan=lifespan)

@app.get("/")
async def health():
    return {
        "status": "running",
        "service": "Oraindus AI",
        "telegram_configured": bool(TOKEN),
        "ai_configured": bool(OPENAI_API_KEY),
    }
