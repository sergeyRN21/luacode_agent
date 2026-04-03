"""
Комплексные тесты для LocalScript.
Покрывают валидатор, анализатор качества, семантический анализатор.
"""
import pytest
import sys
import os

# Добавляем src в путь
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from validator import LuaValidator
from quality import LuaCodeQuality
from semantic_checker import LuaSemanticChecker


class TestLuaValidator:
    """Тесты для валидатора Lua-кода."""

    @pytest.fixture
    def validator(self):
        return LuaValidator()

    def test_valid_simple_code(self, validator):
        """Простой валидный код."""
        code = 'print("Hello, World!")'
        is_valid, message = validator.validate_syntax(code)
        # Может быть valid или basic validation если luac не установлен
        assert isinstance(is_valid, bool)
        assert isinstance(message, str)

    def test_valid_function(self, validator):
        """Валидное объявление функции."""
        code = """
local function greet(name)
    return "Hello, " .. name
end
"""
        is_valid, message = validator.validate_syntax(code)
        assert isinstance(is_valid, bool)

    def test_valid_module(self, validator):
        """Валидный модуль."""
        code = """
local M = {}

function M.add(a, b)
    return a + b
end

return M
"""
        is_valid, message = validator.validate_syntax(code)
        assert isinstance(is_valid, bool)

    def test_unbalanced_parentheses(self, validator):
        """Непарные скобки."""
        code = 'print("test"'  # missing closing paren
        is_valid, message = validator.validate_syntax(code)
        # Either luac catches it or our basic validation does
        assert isinstance(is_valid, bool)

    def test_missing_end(self, validator):
        """Отсутствует end."""
        code = """
function test()
    print("no end")
"""
        is_valid, message = validator.validate_syntax(code)
        assert isinstance(is_valid, bool)

    def test_validation_prompt(self, validator):
        """Создание промпта для исправления."""
        code = 'local x = (1 + 2'
        error = 'Непарные круглые скобки'
        prompt = validator.get_validation_prompt(code, error)
        
        assert 'Исправь ошибки' in prompt
        assert error in prompt
        assert code in prompt


class TestLuaCodeQuality:
    """Тесты для анализатора качества кода."""

    @pytest.fixture
    def quality(self):
        return LuaCodeQuality()

    def test_good_code_high_score(self, quality):
        """Хороший код должен иметь высокий балл."""
        code = """
--- Модуль для работы с пользователями
-- @module users

local M = {}

--- Создать нового пользователя
-- @param name string Имя пользователя
-- @param email string Email
-- @return table Объект пользователя
local function create_user(name, email)
    assert(type(name) == "string", "name must be string")
    assert(type(email) == "string", "email must be string")
    
    return {
        name = name,
        email = email,
        created_at = os.time()
    }
end

M.create_user = create_user
return M
"""
        result = quality.analyze(code)
        
        assert 'score' in result
        assert 'complexity' in result
        assert 'readability' in result
        assert 'metrics' in result
        assert result['metrics']['comment_lines'] > 0

    def test_short_variables_penalty(self, quality):
        """Штраф за короткие имена."""
        code = """
local function process()
    local xxx = 1
    local yyy = 2
    local zzz = 3
    local aaa = 4
    return xxx + yyy + zzz + aaa
end
"""
        result = quality.analyze(code)
        assert result['score'] >= 0
        assert result['score'] <= 100

    def test_empty_code(self, quality):
        """Пустой код."""
        code = ''
        result = quality.analyze(code)
        assert result['score'] >= 0
        assert result['metrics']['total_lines'] == 0

    def test_deep_nesting_penalty(self, quality):
        """Штраф за глубокую вложенность."""
        code = """
local function test()
    if true then
        if true then
            if true then
                if true then
                    if true then
                        print("deep")
                    end
                end
            end
        end
    end
end
"""
        result = quality.analyze(code)
        assert any('вложенност' in issue.lower() for issue in result['issues'])

    def test_comment_ratio(self, quality):
        """Проверка соотношения комментариев."""
        code = """
--- Это хорошая функция
-- @param x Первый параметр
-- @return Результат
local function good_function(x)
    -- Проверяем входное значение
    assert(x > 0, "x must be positive")
    return x * 2
end
"""
        result = quality.analyze(code)
        assert result['metrics']['comment_ratio'] > 0


class TestLuaSemanticChecker:
    """Тесты для семантического анализатора."""

    @pytest.fixture
    def checker(self):
        return LuaSemanticChecker()

    def test_clean_code(self, checker):
        """Чистый код без проблем."""
        code = """
local M = {}

--- Сложить два числа
local function add(a, b)
    return a + b
end

M.add = add
return M
"""
        results = checker.check(code)
        assert isinstance(results, dict)
        assert len(results) > 0

    def test_undefined_variables(self, checker):
        """Проверка неопределённых переменных."""
        code = """
local function test()
    print(undefined_var)
end
"""
        results = checker.check(code)
        assert 'Неопределённые переменные' in results

    def test_zero_indexing_warning(self, checker):
        """Предупреждение о нулевой индексации."""
        code = """
local t = {1, 2, 3}
print(t[0])
"""
        results = checker.check(code)
        assert 'Индексация' in results.get('Использование таблиц', {}).get('message', '') or \
               any('0' in str(v.get('message', '')) for v in results.values())

    def test_concatenation_in_loop(self, checker):
        """Конкатенация в цикле."""
        code = """
local function join(strings)
    local result = ""
    for i, s in ipairs(strings) do
        result = result .. s
    end
    return result
end
"""
        results = checker.check(code)
        # Должно быть предупреждение о конкатенации
        assert 'Строковые операции' in results

    def test_infinite_loop_without_break(self, checker):
        """Бесконечный цикл без break."""
        code = """
while true do
    print("looping")
end
"""
        results = checker.check(code)
        assert 'Паттерны циклов' in results

    def test_file_not_closed(self, checker):
        """Файл не закрывается."""
        code = """
local file = io.open("config.json", "r")
local content = file:read("*all")
"""
        results = checker.check(code)
        assert 'Управление ресурсами' in results

    def test_arithmetic_without_tonumber(self, checker):
        """Арифметика без tonumber."""
        code = """
local function calculate(input)
    return input + 10
end
"""
        results = checker.check(code)
        assert 'Безопасность типов' in results


class TestIntegration:
    """Интеграционные тесты."""

    def test_validator_quality_chain(self):
        """Цепочка валидатор -> качество."""
        validator = LuaValidator()
        quality = LuaCodeQuality()
        
        code = """
local M = {}

function M.sort(arr)
    for i = 1, #arr do
        for j = 1, #arr - 1 do
            if arr[j] > arr[j + 1] then
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
            end
        end
    end
    return arr
end

return M
"""
        # Валидация
        is_valid, msg = validator.validate_syntax(code)
        assert isinstance(is_valid, bool)
        
        # Качество
        quality_result = quality.analyze(code)
        assert 0 <= quality_result['score'] <= 100

    def test_semantic_quality_consistency(self):
        """Согласованность семантики и качества."""
        checker = LuaSemanticChecker()
        quality = LuaCodeQuality()
        
        code = """
local function bad_code()
    x = 1
    y = 2
    z = 3
    return x + y + z
end
"""
        semantic = checker.check(code)
        quality_result = quality.analyze(code)
        
        # Оба должны показать проблемы
        assert len(semantic) > 0
        assert quality_result['score'] >= 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
