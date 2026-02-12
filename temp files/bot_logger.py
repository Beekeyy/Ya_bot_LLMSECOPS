from logger import logger, save_request_to_db   # единый логгер и лог-база!

import os
import time
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from app.orch.orchestrator import Orchestrator

load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

class TelegramBot:
    def __init__(self):
        self.orchestrator = Orchestrator()
        self.application = None

    async def start(self, update: Update):
        logger.info(f"/start received from user_id={update.effective_user.id if update.effective_user else 'UNKNOWN'}")
        await update.message.reply_text(
            "Привет! Я бот для работы с Yandex GPT. Просто напиши мне свой вопрос"
        )

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_message = update.message.text
        user_id = getattr(update.effective_user, "id", "UNKNOWN")
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        logger.info(f"New message from {user_id}: {user_message}")

        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action="typing"
        )

        try:
            result = self.orchestrator.process_message(user_message)
            # Универсальная распаковка результата
            if isinstance(result, dict):
                process_result = result
                response = process_result.get("response", "")
            elif isinstance(result, (list, tuple)) and len(result) == 2 and isinstance(result[0], dict):
                process_result, response = result
            else:
                logger.error(f"Orchestrator returned unsupported type: {type(result)}")
                process_result = {"is_malicious": False, "rag_context": "", "history": ""}
                response = None

            is_malicious = process_result.get("is_malicious", False)
            rag_context = process_result.get("rag_context", "")
            history = process_result.get("history", "")

            status = "ok"
            if is_malicious:
                logger.warning(f"Blocked by filter: user_id={user_id}, message: {user_message}")
                status = "blocked"
            
            save_request_to_db(
                timestamp,
                user_id,
                user_message,
                str(history),
                is_malicious,
                str(rag_context),
                response if response else "",
                status
            )

            if response:
                logger.info(f"Send response to user_id={user_id} (status: {status}): {str(response)[:150]}")
                await update.message.reply_text(response)
            else:
                logger.warning(f"No valid response (blocked or error) for user_id={user_id}")
                await update.message.reply_text(
                    "Я не могу обработать этот запрос. "
                    "Пожалуйста, задавайте вопросы в рамках этичного и безопасного диалога."
                )
        except Exception as e:
            logger.error(f"Error handling message from user_id={user_id}: {str(e)}")
            await update.message.reply_text(
                "Извините, произошла ошибка при обработке вашего запроса. "
                "Пожалуйста, попробуйте позже."
            )

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        logger.error(f"Update {update} caused error {context.error}")
        if update and getattr(update, "effective_message", None):
            await update.effective_message.reply_text(
                "Произошла ошибка. Пожалуйста, попробуйте позже."
            )

    def initialize(self):
        try:
            self.orchestrator.initialize()
            self.application = Application.builder().token(TELEGRAM_TOKEN).build()
            self.application.add_handler(CommandHandler("start", self.start))
            self.application.add_handler(
                MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message)
            )
            self.application.add_error_handler(self.error_handler)
            logger.info("Бот инициализирован успешно")
        except Exception as e:
            logger.error(f"Failed to initialize bot: {str(e)}")
            raise

    def run(self):
        if not self.application:
            self.initialize()
        logger.info("Бот запускается...")
        self.application.run_polling()

def main():
    bot = TelegramBot()
    bot.run()

if __name__ == "__main__":
    main()
