# LocalScript — Автономная генерация Lua-кода
FROM python:3.12-slim

WORKDIR /app

# Установка Lua для валидации
RUN apt-get update && \
    apt-get install -y --no-install-recommends lua5.4 liblua5.4-dev && \
    rm -rf /var/lib/apt/lists/*

# Копирование зависимостей
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование исходного кода
COPY src/ ./src/

# Экспорт порта API
EXPOSE 8000

# Запуск API сервера
CMD ["python", "-m", "uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
