"""
LocalScript — CLI для генерации Lua-кода
"""
import asyncio
import argparse
import sys
from agent import LuaCodeAgent


async def main():
    parser = argparse.ArgumentParser(
        description="LocalScript — генерация Lua-кода с помощью LLM"
    )
    parser.add_argument(
        "description",
        nargs="?",
        help="Описание кода, который нужно сгенерировать"
    )
    parser.add_argument(
        "--local",
        action="store_true",
        help="Использовать локальную модель (Ollama)"
    )
    parser.add_argument(
        "--file", "-f",
        type=argparse.FileType('r', encoding='utf-8'),
        help="Прочитать описание из файла"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Сохранить результат в файл"
    )
    
    args = parser.parse_args()
    
    # Получаем описание
    description = args.description
    if args.file:
        description = args.file.read()
    
    if not description:
        # Интерактивный режим
        print("LocalScript — генерация Lua-кода")
        print("Введите описание (Ctrl+D для завершения):")
        try:
            description = sys.stdin.read()
        except KeyboardInterrupt:
            print("\nОтмена.")
            return
    
    if not description.strip():
        print("Ошибка: пустое описание")
        return
    
    # Создаём агент
    print(f"Инициализация агента ({'локальная модель' if args.local else 'OpenRouter'})...")
    agent = LuaCodeAgent(use_local=args.local)
    
    # Генерация кода
    print("Генерация кода...")
    result = await agent.generate(description)
    
    if result["success"]:
        print("\n✓ Код успешно сгенерирован!")
        print(f"Попыток: {result['attempts']}")
        print("\n" + "="*60)
        print(result["code"])
        print("="*60)
        
        # Сохранение в файл
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(result["code"])
            print(f"\nКод сохранён в: {args.output}")
    else:
        print(f"\n✗ Ошибка генерации: {result['error']}")
        if result["code"]:
            print("\nПоследняя версия кода:")
            print(result["code"])


if __name__ == "__main__":
    asyncio.run(main())
