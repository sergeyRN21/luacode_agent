"""
FastAPI бэкенд для LocalScript — API для генерации Lua-кода.
Поддерживает SSE streaming для отображения кода в реальном времени.
"""
import os
import sys
import json
import asyncio
import logging
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

# Добавляем src в путь
sys.path.insert(0, str(Path(__file__).parent))

from agent import LuaCodeAgent
from validator import LuaValidator
from quality import LuaCodeQuality
from semantic_checker import LuaSemanticChecker

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Глобальные инстансы
agent: Optional[LuaCodeAgent] = None
validator = LuaValidator()
quality_checker = LuaCodeQuality()
semantic_checker = LuaSemanticChecker()


class GenerateRequest(BaseModel):
    description: str = Field(..., min_length=1, max_length=5000)
    use_local: bool = Field(default=False, description="Использовать локальную модель")
    max_retries: int = Field(default=3, ge=1, le=5)


class ValidateRequest(BaseModel):
    code: str = Field(..., min_length=1)


class HealthResponse(BaseModel):
    status: str
    agent_ready: bool
    version: str


class GenerateResponse(BaseModel):
    success: bool
    code: Optional[str]
    error: Optional[str]
    attempts: int
    validation: Optional[dict]
    quality: Optional[dict]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация при запуске."""
    global agent
    logger.info("Инициализация LocalScript API...")
    try:
        agent = LuaCodeAgent(use_local=False, max_retries=3)
        logger.info("Агент успешно инициализирован")
    except Exception as e:
        logger.warning(f"Не удалось инициализировать агент: {e}")
        logger.info("Агент будет инициализирован при первом запросе")
    yield
    logger.info("Остановка LocalScript API...")


app = FastAPI(
    title="LocalScript API",
    description="Автономная система генерации Lua-кода",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Проверка работоспособности."""
    return HealthResponse(
        status="ok",
        agent_ready=agent is not None,
        version="1.0.0"
    )


@app.post("/api/generate", response_model=GenerateResponse)
async def generate_code(req: GenerateRequest):
    """Генерация Lua-кода по описанию."""
    global agent
    
    try:
        if agent is None:
            agent = LuaCodeAgent(use_local=req.use_local, max_retries=req.max_retries)
        
        logger.info(f"Генерация кода: {req.description[:100]}...")
        
        result = await agent.generate(req.description)
        
        # Валидация и анализ качества
        validation = None
        quality = None
        
        if result["success"] and result["code"]:
            # Синтаксическая валидация
            is_valid, msg = validator.validate_syntax(result["code"])
            validation = {"syntax": {"valid": is_valid, "message": msg}}
            
            # Семантическая проверка
            semantic = semantic_checker.check(result["code"])
            validation["semantic"] = semantic
            
            # Анализ качества
            quality = quality_checker.analyze(result["code"])
        
        return GenerateResponse(
            success=result["success"],
            code=result["code"],
            error=result.get("error"),
            attempts=result.get("attempts", 1),
            validation=validation,
            quality=quality
        )
        
    except Exception as e:
        logger.error(f"Ошибка генерации: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/stream")
async def generate_code_stream(req: GenerateRequest):
    """Генерация кода с SSE streaming для отображения прогресса."""
    global agent
    
    async def event_generator():
        try:
            if agent is None:
                agent = LuaCodeAgent(use_local=req.use_local, max_retries=req.max_retries)
            
            # Отправляем статус начала
            yield f"data: {json.dumps({'type': 'status', 'message': 'Инициализация агента...'}, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.1)
            
            yield f"data: {json.dumps({'type': 'status', 'message': 'Генерация кода...'}, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.1)
            
            # Генерация
            result = await agent.generate(req.description)
            
            # Прогресс валидации
            yield f"data: {json.dumps({'type': 'status', 'message': 'Валидация кода...'}, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.1)
            
            # Валидация и качество
            validation = None
            quality = None
            
            if result["success"] and result["code"]:
                is_valid, msg = validator.validate_syntax(result["code"])
                validation = {"syntax": {"valid": is_valid, "message": msg}}
                semantic = semantic_checker.check(result["code"])
                validation["semantic"] = semantic
                quality = quality_checker.analyze(result["code"])
            
            # Финальный результат
            final_data = {
                'type': 'result',
                'success': result["success"],
                'code': result["code"],
                'error': result.get("error"),
                'attempts': result.get("attempts", 1),
                'validation': validation,
                'quality': quality
            }
            
            yield f"data: {json.dumps(final_data, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            error_data = {
                'type': 'error',
                'message': str(e)
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.post("/api/validate")
async def validate_code(req: ValidateRequest):
    """Валидация Lua-кода."""
    try:
        # Синтаксис
        is_valid, msg = validator.validate_syntax(req.code)
        
        # Семантика
        semantic = semantic_checker.check(req.code)
        
        # Качество
        quality = quality_checker.analyze(req.code)
        
        return {
            "syntax": {"valid": is_valid, "message": msg},
            "semantic": semantic,
            "quality": quality
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/examples")
async def get_examples():
    """Получить примеры промптов."""
    return {
        "examples": [
            {
                "title": "Сортировка пузырьком",
                "description": "Функция сортировки массива пузырьком с оптимизацией"
            },
            {
                "title": "JSON конфигурация",
                "description": "Модуль для чтения, валидации и загрузки JSON конфигурации"
            },
            {
                "title": "HTTP роутер",
                "description": "Простой HTTP роутер с поддержкой middleware"
            },
            {
                "title": "Логгер",
                "description": "Модуль логирования с уровнями, форматированием и ротацией файлов"
            },
            {
                "title": "ООП класс",
                "description": "Класс LinkedList с методами добавления, удаления и итерации"
            },
            {
                "title": "Асинхронный пул",
                "description": "Пулы воркеров с coroutine для параллельной обработки задач"
            }
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
