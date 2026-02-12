import logging
from app.filter.filter import is_malicious_prompt
from app.llm.LLM_gateway import YandexGPT
from app.rag.RAG import RAGService

logger = logging.getLogger(__name__)


class Orchestrator:
    def __init__(self):
        self.llm = YandexGPT()
        self.rag = RAGService()
        
    def initialize(self):
        """Инициализация всех компонентов"""
        try:
            self.llm.get_iam_token()
            logger.info("LLM initialized successfully")
            
            self.rag.initialize()
            
        except Exception as e:
            logger.error(f"Failed to initialize orchestrator: {str(e)}")
            raise
    
    def process_message(self, user_message):
        """Обработка сообщения пользователя"""

        if is_malicious_prompt(user_message):
            logger.warning(f"Модель-модератор заблокировала запрос: '{user_message[:100]}...'")
            return None, "Запрос заблокирован модератором"
        
        if not user_message.strip():
            return None, "Пустой запрос"
        
        try:
            messages = self.rag.prepare_messages(user_message)
            response = self.llm.ask_gpt(messages)
            return messages, response
            
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")
            return None, f"Ошибка обработки: {str(e)}"
