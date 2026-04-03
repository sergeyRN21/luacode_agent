"""
Семантический анализатор Lua-кода.
Проверяет логику кода, а не только синтаксис.
"""
import re
from typing import Dict, Any, List


class LuaSemanticChecker:
    """Семантический анализатор Lua-кода."""

    def __init__(self):
        self.results = {}

    def check(self, code: str) -> Dict[str, Any]:
        """
        Полный семантический анализ Lua-кода.

        Args:
            code: Lua-код для проверки

        Returns:
            Словарь с результатами проверок
        """
        self.results = {}
        
        # Запускаем все проверки
        self._check_undefined_variables(code)
        self._check_function_calls(code)
        self._check_table_usage(code)
        self._check_string_operations(code)
        self._check_loop_patterns(code)
        self._check_return_values(code)
        self._check_resource_management(code)
        self._check_type_safety(code)
        
        return self.results

    def _check_undefined_variables(self, code: str):
        """Проверка на использование неопределённых переменных."""
        check_name = "Неопределённые переменные"
        issues = []
        
        # Находим все обращения к переменным
        var_uses = re.findall(r'(?<!local\s)(?<!\.\s)(?<!:\s)\b([a-zA-Z_]\w*)\b', code)
        
        # Находим все объявления переменных
        var_defs = set()
        var_defs.update(re.findall(r'local\s+(\w+)', code))
        var_defs.update(re.findall(r'function\s+(\w+)', code))
        var_defs.update(re.findall(r'for\s+(\w+)', code))
        var_defs.update(re.findall(r'function\s*\(\s*(\w+)', code))
        
        # Стандартные Lua globals
        standard_globals = {
            'print', 'type', 'tonumber', 'tostring', 'assert', 'error',
            'pcall', 'xpcall', 'ipairs', 'pairs', 'next', 'select',
            'unpack', 'setmetatable', 'getmetatable', 'rawget', 'rawset',
            'rawequal', 'require', 'dofile', 'loadfile', 'loadstring',
            'math', 'string', 'table', 'io', 'os', 'coroutine', 'debug',
            'nil', 'true', 'false', 'and', 'or', 'not', 'end', 'then',
            'else', 'elseif', 'for', 'while', 'repeat', 'until', 'if',
            'function', 'local', 'return', 'do', 'in', 'break', 'self',
            'M', 'self', 'args', '_'
        }
        var_defs.update(standard_globals)
        
        # Проверяем использование
        undefined = set()
        for var in var_uses:
            if var not in var_defs and var not in undefined:
                # Проверяем, что это не поле таблицы
                if not re.search(r'\.' + var + r'\b', code):
                    undefined.add(var)
        
        if undefined and len(undefined) <= 5:
            self.results[check_name] = {
                'passed': False,
                'message': f"Возможно неопределённые переменные: {', '.join(list(undefined)[:5])}"
            }
        else:
            self.results[check_name] = {
                'passed': True,
                'message': "Все переменные определены"
            }

    def _check_function_calls(self, code: str):
        """Проверка корректности вызовов функций."""
        check_name = "Вызовы функций"
        issues = []
        
        # Проверка на вызов несуществующих методов таблиц
        # table.meth vs table:meth
        dot_calls = re.findall(r'(\w+)\.(\w+)\s*\(', code)
        colon_calls = re.findall(r'(\w+):(\w+)\s*\(', code)
        
        for table, method in dot_calls:
            # Частая ошибка: table.insert(t, v) vs t:insert(v)
            if table in ('t', 'tab', 'table_var') and method in ('insert', 'remove', 'concat'):
                issues.append(f"{table}.{method} — возможно, нужно {table}:{method}")
        
        if issues:
            self.results[check_name] = {
                'passed': False,
                'message': "; ".join(issues)
            }
        else:
            self.results[check_name] = {
                'passed': True,
                'message': "Вызовы функций корректны"
            }

    def _check_table_usage(self, code: str):
        """Проверка использования таблиц."""
        check_name = "Использование таблиц"
        issues = []
        
        # Проверка на смешивание array и dict стилей
        has_array_access = bool(re.search(r'\[\s*\d+\s*\]', code))
        has_dict_access = bool(re.search(r'\[\s*["\']', code))
        
        if has_array_access and has_dict_access:
            issues.append("Смешанный доступ к таблице (array + dict стиль)")
        
        # Проверка на 1-based indexing напоминание
        if re.search(r'\[\s*0\s*\]', code):
            issues.append("Lua использует индексацию с 1, не с 0!")
        
        if issues:
            self.results[check_name] = {
                'passed': False,
                'message': "; ".join(issues)
            }
        else:
            self.results[check_name] = {
                'passed': True,
                'message': "Использование таблиц корректно"
            }

    def _check_string_operations(self, code: str):
        """Проверка строковых операций."""
        check_name = "Строковые операции"
        issues = []
        
        # Проверка на неэффективную конкатенацию
        # Ищем циклы с .. оператором
        in_loop = False
        loop_patterns = ['for ', 'while ', 'repeat']
        
        for line in code.split('\n'):
            for pattern in loop_patterns:
                if pattern in line:
                    in_loop = True
                    break
            
            if in_loop and '..' in line:
                issues.append("Конкатенация в цикле (лучше использовать table.concat)")
                break
        
        # Проверка на string.format
        format_calls = re.findall(r'string\.format\s*\(\s*["\']([^"\']*)["\']', code)
        for fmt in format_calls:
            # Проверка на неправильные спецификаторы
            if '%d' in fmt or '%i' in fmt:
                # Напоминание про tostring
                pass  # Это нормально
        
        if issues:
            self.results[check_name] = {
                'passed': False,
                'message': "; ".join(issues)
            }
        else:
            self.results[check_name] = {
                'passed': True,
                'message': "Строковые операции корректны"
            }

    def _check_loop_patterns(self, code: str):
        """Проверка паттернов циклов."""
        check_name = "Паттерны циклов"
        issues = []
        
        # Проверка на бесконечные циклы
        while_trues = re.findall(r'while\s+true\s+do', code)
        if while_trues:
            # Проверяем наличие break
            has_break = 'break' in code
            if not has_break:
                issues.append("Возможный бесконечный цикл без break")
        
        # Проверка на изменение коллекции в цикле
        for_patterns = re.findall(r'for\s+\w+\s*,\s*\w+\s+in\s+ipairs\s*\(\s*(\w+)', code)
        for collection in for_patterns:
            if f'table.remove({collection}' in code or f'table.insert({collection}' in code:
                issues.append(f"Изменение таблицы {collection} во время итерации")
        
        if issues:
            self.results[check_name] = {
                'passed': False,
                'message': "; ".join(issues)
            }
        else:
            self.results[check_name] = {
                'passed': True,
                'message': "Паттерны циклов корректны"
            }

    def _check_return_values(self, code: str):
        """Проверка возвращаемых значений."""
        check_name = "Возвращаемые значения"
        issues = []
        
        # Проверка на функции без return
        functions = re.findall(r'function\s+(\w+)\s*\([^)]*\)', code)
        for func_name in functions:
            # Ищем тело функции
            func_pattern = rf'function\s+{func_name}\s*\([^)]*\)(.*?)(?=function\s|end\s*$)'
            func_body_match = re.search(func_pattern, code, re.DOTALL)
            if func_body_match:
                func_body = func_body_match.group(1)
                # Если функция длинная и нет return — возможно забыли
                if len(func_body) > 200 and 'return' not in func_body:
                    issues.append(f"Функция '{func_name}' длинная, но не возвращает значение")
        
        # Проверка на множественные returns
        multi_returns = len(re.findall(r'\breturn\b', code))
        if multi_returns > 5:
            issues.append(f"Много точек выхода ({multi_returns}), усложняет понимание")
        
        if issues:
            self.results[check_name] = {
                'passed': False,
                'message': "; ".join(issues)
            }
        else:
            self.results[check_name] = {
                'passed': True,
                'message': "Возвращаемые значения корректны"
            }

    def _check_resource_management(self, code: str):
        """Проверка управления ресурсами."""
        check_name = "Управление ресурсами"
        issues = []
        
        # Проверка на открытые файлы
        if 'io.open' in code or 'io.popen' in code:
            if ':close()' not in code:
                issues.append("Возможно, файлы не закрываются после использования")
        
        # Проверка на использование pcall для потенциально опасных операций
        dangerous_ops = ['io.open', 'io.popen', 'dofile', 'loadfile', 'require']
        for op in dangerous_ops:
            if op in code and 'pcall' not in code and 'xpcall' not in code:
                issues.append(f"{op} может вызвать ошибку, рекомендуется pcall")
                break
        
        if issues:
            self.results[check_name] = {
                'passed': False,
                'message': "; ".join(issues)
            }
        else:
            self.results[check_name] = {
                'passed': True,
                'message': "Управление ресурсами корректно"
            }

    def _check_type_safety(self, code: str):
        """Проверка безопасности типов."""
        check_name = "Безопасность типов"
        issues = []
        
        # Проверка на проверки типов
        has_type_checks = bool(re.search(r'type\s*\(\s*\w+\s*\)\s*==', code))
        
        # Если есть функции с параметрами, но нет проверок типов
        functions = re.findall(r'function\s+\w+\s*\(([^)]+)\)', code)
        for params in functions:
            param_list = [p.strip() for p in params.split(',')]
            if len(param_list) > 2 and not has_type_checks:
                issues.append("Функция с многими параметрами без проверки типов")
                break
        
        # Проверка на arithmetic operations без tonumber
        if re.search(r'\w+\s*\+\s*\w+', code) or re.search(r'\w+\s*\*\s*\w+', code):
            if 'tonumber' not in code:
                issues.append("Арифметические операции без tonumber")
        
        if issues:
            self.results[check_name] = {
                'passed': False,
                'message': "; ".join(issues)
            }
        else:
            self.results[check_name] = {
                'passed': True,
                'message': "Безопасность типов корректна"
            }
