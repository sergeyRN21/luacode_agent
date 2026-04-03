from dotenv import load_dotenv
import os

load_dotenv()
from langchain_openai import ChatOpenAI

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise EnvironmentError("Установите OPENROUTER_API_KEY в файле .env")


def get_model(model_name: str = "qwen/qwen3.5-9b", use_local: bool = False):
    """
    Получение экземпляра LLM модели.

    Args:
        model_name: Название модели
        use_local: Если True, используется локальная модель через Ollama

    Returns:
        Экземпляр ChatOpenAI
    """
    if use_local:
        # Локальная модель через Ollama (для продакшена)
        return ChatOpenAI(
            model_name="llama3",  # или другая модель из Ollama
            base_url="http://localhost:11434/v1",
            api_key="ollama",  # Ollama не требует ключа
        )

    # OpenRouter (для тестирования)
    return ChatOpenAI(
        model=model_name,
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY,
        temperature=0.3,  # Ниже температура для более детерминированного кода
    )