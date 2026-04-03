import subprocess
import tempfile
import os


class LuaValidator:
    """Валидатор Lua-кода с проверкой синтаксиса."""

    def __init__(self):
        self.last_error = ""

    def validate_syntax(self, code: str) -> tuple[bool, str]:
        """
        Проверка синтаксиса Lua-кода.

        Args:
            code: Lua-код для проверки

        Returns:
            Кортеж (успешно, сообщение об ошибке)
        """
        try:
            # Создаём временный файл с кодом
            with tempfile.NamedTemporaryFile(
                mode='w', suffix='.lua', delete=False
            ) as f:
                f.write(code)
                temp_path = f.name

            # Проверяем синтаксис через luac -p
            result = subprocess.run(
                ['luac', '-p', temp_path],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                self.last_error = ""
                return True, "Синтаксис корректен"
            else:
                self.last_error = result.stderr.strip()
                return False, self.last_error

        except FileNotFoundError:
            # Если luac не установлен, используем базовую проверку
            return self._basic_validation(code)
        except subprocess.TimeoutExpired:
            return False, "Превышено время проверки"
        except Exception as e:
            return False, f"Ошибка валидации: {str(e)}"
        finally:
            # Удаляем временный файл
            if 'temp_path' in locals():
                try:
                    os.unlink(temp_path)
                except:
                    pass

    def _basic_validation(self, code: str) -> tuple[bool, str]:
        """Базовая проверка без luac."""
        errors = []

        # Проверка баланса скобок
        if code.count('(') != code.count(')'):
            errors.append("Непарные круглые скобки")
        if code.count('[') != code.count(']'):
            errors.append("Непарные квадратные скобки")
        if code.count('{') != code.count('}'):
            errors.append("Непарные фигурные скобки")

        # Проверка ключевых слов
        if 'function' in code and 'end' not in code:
            errors.append("Отсутствует 'end' для function")
        if 'if ' in code and 'end' not in code:
            errors.append("Отсутствует 'end' для if")
        if 'for ' in code and 'end' not in code:
            errors.append("Отсутствует 'end' для for")
        if 'while ' in code and 'end' not in code:
            errors.append("Отсутствует 'end' для while")

        if errors:
            return False, "; ".join(errors)
        return True, "Базовая проверка пройдена"

    def get_validation_prompt(self, code: str, error: str) -> str:
        """
        Создание промпта для исправления ошибок.

        Args:
            code: Исходный код с ошибками
            error: Сообщение об ошибке

        Returns:
            Промпт для исправления
        """
        return f"""
Исправь ошибки в следующем Lua-коде.

Ошибка: {error}

Исходный код:
```lua
{code}
```

Верни только исправленный код без объяснений.
""".strip()
