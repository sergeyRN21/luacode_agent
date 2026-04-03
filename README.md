# LocalScript — Автономная генерация Lua-кода с AI

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-009688.svg)](https://fastapi.tiangolo.com/)

> **Полностью автономная агентская система** для генерации и валидации production-ready Lua-кода на локальной LLM — **без отправки данных во внешние сервисы**.

## 🎯 Назначение

LocalScript решает задачу генерации качественного Lua-кода для инженеров:
- **Generative AI Engineers** — быстрые прототипы Lua скриптов
- **Backend Developers** — готовые модули с обработкой ошибок
- **MLOps Engineers** — Lua скрипты для ML pipelines
- **DevOps** — конфигурации, роутеры, утилиты

## ✨ Возможности

### 🔒 Полная автономность
- Локальная LLM через Ollama — данные не покидают ваш сервер
- Валидация синтаксиса через `luac` локально
- Семантический анализ без внешних зависимостей

### 🧠 Интеллектуальная генерация
- Production-ready код с комментариями и docstrings
- Автоматическая обработка ошибок и edge cases
- Следование Lua best practices и идиомам

### ✅ Многоуровневая валидация
1. **Синтаксическая** — проверка через `luac -p` + fallback
2. **Семантическая** — 8 проверок логики кода
3. **Качество** — метрики сложности, читаемости, best practices

### 🔄 Автоисправление
- До 3 попыток автоматического исправления ошибок
- Контекстные промпты с информацией об ошибках
- Логирование всех попыток

### 🎨 Веб-интерфейс
- Современный UI на React + shadcn/ui
- Real-time отображение прогресса
- Вкладки: Код, Валидация, Качество
- Копирование и скачивание кода

## 🏗 Архитектура

```
┌─────────────────────────────────────────────────┐
│                 Web UI (React)                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │  Prompt  │  │   Code   │  │  Validation  │  │
│  │  Input   │  │  Output  │  │   Metrics    │  │
│  └──────────┘  └──────────┘  └──────────────┘  │
└─────────────────────┬───────────────────────────┘
                      │ REST API (SSE)
┌─────────────────────▼───────────────────────────┐
│              FastAPI Backend                    │
│  ┌──────────────────────────────────────────┐  │
│  │         LuaCodeAgent                     │  │
│  │  ┌────────┐ ┌──────────┐ ┌───────────┐  │  │
│  │  │ LLM    │ │Validator │ │  Quality  │  │  │
│  │  │Model   │ │+Semantic │ │  Analyzer │  │  │
│  │  └────────┘ └──────────┘ └───────────┘  │  │
│  └──────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────┐
│           Local LLM (Ollama)                    │
│  qwen2.5-coder:7b / llama3 / etc.              │
└─────────────────────────────────────────────────┘
```

## 🚀 Быстрый старт

### 1. Установка

```bash
git clone <repository-url>
cd luacode_agent
pip install -r requirements.txt
```

### 2. Настройка

```bash
# Для разработки (OpenRouter)
cp .env.example .env
# Вставьте ключ: https://openrouter.ai/keys

# Для продакшена (локально)
ollama pull qwen2.5-coder:7b
```

### 3. Запуск

#### CLI режим
```bash
# Простая генерация
python src/main.py "Функция сортировки массива"

# Сохранение в файл
python src/main.py "HTTP роутер" -o router.lua

# Локальная модель
python src/main.py --local "JSON парсер"
```

#### Web UI
```bash
# Backend
python -m uvicorn src.api:app --reload --port 8000

# Frontend (в другом терминале)
cd web
npm install
npm run dev
```

Откройте http://localhost:3000

#### Docker
```bash
docker-compose up -d
# API: http://localhost:8000
# Web: http://localhost:3000
```

## 📡 API Endpoints

### POST /api/generate
Генерация Lua-кода.

```json
{
  "description": "Функция сортировки пузырьком",
  "use_local": false,
  "max_retries": 3
}
```

Response:
```json
{
  "success": true,
  "code": "local function bubble_sort(arr)\n...",
  "error": null,
  "attempts": 1,
  "validation": {
    "syntax": {"valid": true, "message": "Синтаксис корректен"},
    "semantic": {...}
  },
  "quality": {
    "score": 85,
    "complexity": "75/100",
    "readability": "90/100"
  }
}
```

### POST /api/generate/stream
Генерация с SSE streaming для real-time прогресса.

### POST /api/validate
Валидация существующего Lua-кода.

### GET /api/health
Проверка работоспособности системы.

### GET /api/examples
Список примеров промптов.

## 🧪 Тестирование

```bash
# Запуск всех тестов
pytest tests/ -v

# С отчётом
pytest tests/ --tb=short

# Benchmark suite
python examples/benchmark.py --output results.json
```

## 📊 Метрики качества

LocalScript оценивает код по трём осям:

| Метрика | Описание | Вес |
|---------|----------|-----|
| **Сложность** | Цикломатическая сложность, вложенность | 30% |
| **Читаемость** | Комментарии, имена, длина строк | 40% |
| **Best Practices** | local, обработка ошибок, паттерны | 30% |

### Семантические проверки

- ✓ Неопределённые переменные
- ✓ Корректность вызовов функций
- ✓ Использование таблиц (1-based indexing)
- ✓ Строковые операции (concat в цикле)
- ✓ Паттерны циклов (бесконечные, модификация)
- ✓ Возвращаемые значения
- ✓ Управление ресурсами (файлы, pcall)
- ✓ Безопасность типов

## 🎨 Примеры использования

### Generative AI Engineer
```python
from src.agent import LuaCodeAgent
import asyncio

async def create_ml_preprocessor():
    agent = LuaCodeAgent(use_local=True)
    result = await agent.generate(
        "Модуль для нормализации и токенизации текста для NLP"
    )
    if result["success"]:
        with open("preprocessor.lua", "w") as f:
            f.write(result["code"])

asyncio.run(create_ml_preprocessor())
```

### DevOps
```bash
# Генерация конфига для Nginx в Lua
python src/main.py "Модуль dynamic upstream с health checks" -o upstream.lua
```

## 🔧 Конфигурация

### config.yaml
```yaml
model:
  local:
    provider: ollama
    model: qwen2.5-coder:7b
    base_url: http://localhost:11434/v1
  cloud:
    provider: openrouter
    model: qwen/qwen2.5-coder-32b-instruct
    temperature: 0.3

validation:
  max_retries: 3
  syntax_check: true
  semantic_check: true
  quality_threshold: 60
```

## 🏆 Benchmark результаты

Запуск benchmark suite из 6 примеров:

```
✓ Successful: 6/6
Average Quality Score: 82.3/100
Average Generation Time: 12.4s
Average Features Coverage: 91.7%
```

Детальные результаты в `examples/results.json`.

## 📁 Структура проекта

```
luacode_agent/
├── src/
│   ├── agent.py           # LangGraph агент
│   ├── model.py           # Конфигурация моделей
│   ├── validator.py       # Синтаксическая валидация
│   ├── quality.py         # Метрики качества
│   ├── semantic_checker.py # Семантический анализ
│   ├── api.py             # FastAPI сервер
│   └── main.py            # CLI интерфейс
├── web/
│   ├── src/
│   │   ├── App.tsx        # React приложение
│   │   └── components/    # shadcn/ui компоненты
│   └── package.json
├── tests/
│   └── test_core.py       # Unit тесты
├── examples/
│   └── benchmark.py       # Benchmark suite
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## 🔐 Безопасность

- ✅ **Локальная обработка** — код и промпты не покидают сервер
- ✅ **Без внешних API** (в production режиме)
- ✅ **Валидация всего кода** перед использованием
- ✅ **Изоляция** через Docker контейнеры

## 🚀 Roadmap

- [ ] Поддержка LuaRocks пакетов
- [ ] Unit test generation
- [ ] Performance profiling
- [ ] Code refactoring mode
- [ ] Multi-file projects
- [ ] LSP integration

## 📄 Лицензия

MIT

## 🤝 Контрибьюция

1. Fork репозиторий
2. Создайте feature branch (`git checkout -b feature/amazing-feature`)
3. Commit изменения (`git commit -m 'Add amazing feature'`)
4. Push в branch (`git push origin feature/amazing-feature`)
5. Откройте Pull Request

---

**LocalScript** — генерация Lua-кода, которому можно доверять.
