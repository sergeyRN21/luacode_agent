# Quick Start Guide

## 1. Установка

```bash
# Клонировать репозиторий
git clone <url>
cd luacode_agent

# Установить зависимости
pip install -r requirements.txt
```

## 2. Настройка

```bash
# Скопировать .env
cp .env.example .env

# Получить API ключ: https://openrouter.ai/keys
# Вставить в .env:
# OPENROUTER_API_KEY=your-key-here
```

## 3. Запуск CLI

```bash
# Простая генерация
python src/main.py "Сортировка массива"

# Сохранение в файл
python src/main.py "HTTP сервер" -o server.lua
```

## 4. Запуск Web UI

```bash
# Terminal 1: API
python -m uvicorn src.api:app --reload

# Terminal 2: Web
cd web
npm install
npm run dev

# Открыть http://localhost:3000
```

## 5. Docker

```bash
docker-compose up -d
# API: http://localhost:8000
# Web: http://localhost:3000
```

## 6. Тесты

```bash
pytest tests/ -v
```

## 7. Benchmark

```bash
python examples/benchmark.py --output results.json
```
