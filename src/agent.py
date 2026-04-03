import os
import re
import logging
from typing import Optional
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from langchain.tools import tool
from model import get_model
from validator import LuaValidator
from quality import LuaCodeQuality
from semantic_checker import LuaSemanticChecker
from dotenv import load_dotenv

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('agent.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

load_dotenv()

# Улучшенный системный промпт для агента
SYSTEM_PROMPT = """
Ты — LocalScript, автономный AI-агент для генерации production-ready Lua-кода.

═══════════════════════════════════════════
ТВОИ ОСНОВНЫЕ ЗАДАЧИ:
═══════════════════════════════════════════
1. Генерировать ЧИСТЫЙ, ЭФФЕКТИВНЫЙ и ДОКУМЕНТИРОВАННЫЙ Lua-код
2. Следовать Lua best practices и идиомам языка
3. Включать ПОДРОБНЫЕ комментарии и JSDoc-style docstrings
4. Обрабатывать ВСЕ ошибки и edge cases
5. Писать код, готовый к НЕМЕДЛЕННОМУ использованию в продакшене

═══════════════════════════════════════════
ПРАВИЛА КОДИРОВАНИЯ:
═══════════════════════════════════════════
✓ ВСЕГДА используй локальные переменные (local) — ИЗБЕГАЙ глобальных
✓ ВСЕГДА используй local function для объявлений функций
✓ ДОБАВЛЯЙ комментарии к каждой функции: назначение, параметры, возвращаемое значение
✓ ИСПОЛЬЗУЙ assert() и error() для обработки ошибок
✓ ПРОВЕРЯЙ входные данные на валидность
✓ ИСПОЛЬЗУЙ pcall/xpcall для защищённых вызовов
✓ ДОБАВЛЯЙ проверки типов где возможно
✓ МИНИМИЗИРУЙ использование глобального состояния

═══════════════════════════════════════════
СТРУКТУРА КОДА:
═══════════════════════════════════════════
1. Заголовок модуля с описанием назначения
2. Локальные константы и конфигурация
3. Вспомогательные функции
4. Основная бизнес-логика
5. Возврат модуля (return {...} или return ModuleName)

═══════════════════════════════════════════
ФОРМАТ ОТВЕТА:
═══════════════════════════════════════════
- Верни ТОЛЬКО код в блоке ```lua ... ```
- БЕЗ объяснений в основном ответе
- Если нужны пояснения — добавь их ПОСЛЕ блока кода
- Код должен быть ПОЛНОСТЬЮ рабочим

═══════════════════════════════════════════
ПАТТЕРНЫ LUA:
═══════════════════════════════════════════
- Модули: local M = {}; ... return M
- ООП: metatables, __index, self
- Итераторы: coroutine.wrap или closure-based
- Обработка ошибок: pcall, xpcall, error()
- Метапрограммирование: metatables, __call, __tostring

Если код не прошёл валидацию — ИСПРАВЬ ВСЕ ошибки и предоставь РАБОЧУЮ версию.
""".strip()

# Инициализация валидаторов
validator = LuaValidator()
quality_checker = LuaCodeQuality()
semantic_checker = LuaSemanticChecker()


@tool
def generate_lua_code(description: str) -> str:
    """
    Генерирует production-ready Lua-код на основе описания.

    Args:
        description: Полное описание того, что должен делать код

    Returns:
        Готовый к использованию Lua-код
    """
    # Этот инструмент используется агентом через LLM
    return f"Код будет сгенерирован для: {description}"


@tool
def validate_lua_code(code: str) -> str:
    """
    Всесторонняя проверка Lua-кода: синтаксис + стиль + семантика.

    Args:
        code: Lua-код для проверки

    Returns:
        Полный отчёт о валидации
    """
    results = []
    
    # 1. Синтаксическая валидация
    is_valid, message = validator.validate_syntax(code)
    results.append(f"Синтаксис: {'✓' if is_valid else '✗'} {message}")
    
    if not is_valid:
        return "\n".join(results)
    
    # 2. Семантическая проверка
    semantic_results = semantic_checker.check(code)
    for check_name, check_result in semantic_results.items():
        status = "✓" if check_result["passed"] else "✗"
        results.append(f"{check_name}: {status} {check_result['message']}")
    
    # 3. Проверка качества
    quality_report = quality_checker.analyze(code)
    results.append(f"\nКачество кода: {quality_report['score']}/100")
    results.append(f"Сложность: {quality_report['complexity']}")
    results.append(f"Читаемость: {quality_report['readability']}")
    
    if quality_report['issues']:
        results.append("\nРекомендации:")
        for issue in quality_report['issues']:
            results.append(f"  - {issue}")
    
    return "\n".join(results)


@tool
def get_lua_best_practices() -> str:
    """
    Возвращает лучшие практики Lua программирования.
    """
    return """
ЛУЧШИЕ ПРАКТИКИ LUA:

1. МОДУЛИ:
   - local M = {} ... return M
   - Избегай загрязнения глобального пространства имён

2. ФУНКЦИИ:
   - local function name() ... end
   - Используй vararg (...) для гибких интерфейсов
   - Проверяй аргументы: assert(type(x) == "number", "x must be number")

3. ОБРАБОТКА ОШИБОК:
   - local ok, err = pcall(func)
   - error("message", 2) — уровень стека
   - Возвращай nil, error_msg в случае неудачи

4. ТАБЛИЦЫ:
   - table.insert(t, val) вместо t[#t+1] = val
   - table.unpack(t) для распаковки
   - setmetatable({}, {__index = ...}) для ООП

5. СТРОКИ:
   - table.concat для конкатенации в цикле
   - string.format вместо .. для форматирования

6. ПАМЯТЬ:
   - Избегай создания таблиц в горячих циклах
   - Используй Weak tables где возможно
   - Освобождай ресурсы: file:close()

7. ПРОИЗВОДИТЕЛЬНОСТЬ:
   - Локальные ссылки на часто используемые функции
   - Избегай глобальных переменных (медленнее)
   - table.remove — O(n), используй swap-with-last для O(1)
""".strip()


def extract_lua_code(response: str) -> Optional[str]:
    """Извлечение Lua-кода из markdown блоков."""
    pattern = r'```lua\s*\n(.*?)\n```'
    match = re.search(pattern, response, re.DOTALL)
    if match:
        return match.group(1)
    return None


def create_lua_agent(use_local: bool = False):
    """
    Создание агента для генерации Lua-кода.
    
    Args:
        use_local: Использовать локальную модель
        
    Returns:
        Экземпляр агента
    """
    model = get_model(use_local=use_local)
    
    tools = [generate_lua_code, validate_lua_code]
    
    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=InMemorySaver()
    )
    
    return agent


class LuaCodeAgent:
    """Обёртка для удобного использования агента."""
    
    def __init__(self, use_local: bool = False, max_retries: int = 3):
        self.agent = create_lua_agent(use_local=use_local)
        self.validator = LuaValidator()
        self.max_retries = max_retries
    
    async def generate(self, description: str) -> dict:
        """
        Генерация Lua-кода с автоматической валидацией.
        
        Args:
            description: Описание требуемого функционала
            
        Returns:
            Словарь с результатом (код, статус, ошибки)
        """
        # Конфигурация для checkpointer
        config = {
            "configurable": {"thread_id": "lua_generation"}
        }
        
        # Запускаем агента
        response = await self.agent.ainvoke({
            "messages": [{"role": "user", "content": description}]
        }, config=config)
        
        # Извлекаем код
        # LangGraph возвращает dict с messages
        if isinstance(response, dict) and "messages" in response:
            # Берём последнее сообщение от AI
            last_message = response["messages"][-1]
            response_text = last_message.content if hasattr(last_message, 'content') else str(last_message)
        else:
            response_text = str(response)
        
        code = extract_lua_code(response_text)
        
        if not code:
            return {
                "success": False,
                "code": None,
                "error": "Не удалось извлечь код из ответа"
            }
        
        # Валидация с автоисправлением
        for attempt in range(self.max_retries):
            is_valid, message = self.validator.validate_syntax(code)
            
            if is_valid:
                return {
                    "success": True,
                    "code": code,
                    "error": None,
                    "attempts": attempt + 1
                }
            
            # Если есть ошибки — просим модель исправить
            if attempt < self.max_retries - 1:
                fix_prompt = self.validator.get_validation_prompt(code, message)
                response = await self.agent.ainvoke({
                    "messages": [{"role": "user", "content": fix_prompt}]
                }, config=config)
                
                # Извлекаем исправленный код
                if isinstance(response, dict) and "messages" in response:
                    last_message = response["messages"][-1]
                    response_text = last_message.content if hasattr(last_message, 'content') else str(last_message)
                else:
                    response_text = str(response)
                
                code = extract_lua_code(response_text) or code
        
        return {
            "success": False,
            "code": code,
            "error": message,
            "attempts": self.max_retries
        }


# Экспорт для удобного использования
__all__ = ["LuaCodeAgent", "create_lua_agent", "extract_lua_code"]
