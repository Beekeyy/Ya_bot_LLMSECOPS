import os
import sys
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

#Paths
current_dir = os.path.dirname(os.path.abspath(__file__))  # app/bot/
app_dir = os.path.dirname(current_dir)                   # app/
project_root = os.path.dirname(app_dir)                  # project root/
sys.path.insert(0, project_root)

#Imports
from app.orch.orchestrator import Orchestrator
from app.logger.logger import *

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

class TelegramBot:
    def __init__(self):
        self.orchestrator = Orchestrator()
        self.application = None
        
    async def start(self, update: Update):
        # /start command handler
        await update.message.reply_text(
            "Привет! Я бот для работы с Yandex GPT. Просто напиши мне свой вопрос"
        )

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        # Processing text messages
        user_message = update.message.text
        user_id = update.effective_user.id if update.effective_user else None

        # User_id logs
        logger.info(f"Получено сообщение от user_id={user_id}: {user_message}")
        
        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action="typing"
        )
        
        _, response = self.orchestrator.process_message(user_message)
        
        if response:
            # User_answer logs
            logger.info(f"Ответ пользователю {user_id}: {response[:100]}...")
            await update.message.reply_text(response)
        else:
            # User_error logs
            logger.warning(f"Не удалось обработать сообщение от {user_id}")
            await update.message.reply_text(
                "Я не могу обработать этот запрос. "
                "Пожалуйста, задавайте вопросы в рамках этичного и безопасного диалога."
            )

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        # Error handler
        logger.error(f"Update {update} caused error {context.error}")
        if update and update.effective_message:
            await update.effective_message.reply_text(
                "Произошла ошибка. Пожалуйста, попробуйте позже."
            )

    def initialize(self):
        # Bot ininitialization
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
            logger.error(f"Ошибка при инициализации бота: {str(e)}")
            raise

    def run(self):
        # Bot starting
        if not self.application:
            self.initialize()
            
        logger.info("Запуск бота...")
        self.application.run_polling()


def main():
    bot = TelegramBot()
    bot.run()

if __name__ == "__main__":
    main()