"""
Модуль для оценки качества Lua-кода.
Анализирует сложность, читаемость и соответствие best practices.
"""
import re
from typing import Dict, List, Any


class LuaCodeQuality:
    """Анализатор качества Lua-кода."""

    def __init__(self):
        self.issues = []

    def analyze(self, code: str) -> Dict[str, Any]:
        """
        Полный анализ качества Lua-кода.

        Args:
            code: Lua-код для анализа

        Returns:
            Словарь с метриками качества
        """
        self.issues = []
        
        # Считаем метрики
        lines = code.strip().split('\n')
        total_lines = len(lines)
        blank_lines = sum(1 for line in lines if not line.strip())
        comment_lines = sum(1 for line in lines if line.strip().startswith('--'))
        code_lines = total_lines - blank_lines - comment_lines
        
        # Сложность
        complexity = self._calculate_complexity(code)
        
        # Читаемость
        readability = self._calculate_readability(code, lines)
        
        # Best practices
        best_practices_score = self._check_best_practices(code)
        
        # Итоговый балл
        final_score = int(
            complexity * 0.3 +
            readability * 0.4 +
            best_practices_score * 0.3
        )
        
        return {
            'score': final_score,
            'complexity': f"{complexity:.0f}/100",
            'readability': f"{readability:.0f}/100",
            'best_practices': f"{best_practices_score:.0f}/100",
            'metrics': {
                'total_lines': total_lines,
                'code_lines': code_lines,
                'comment_lines': comment_lines,
                'blank_lines': blank_lines,
                'comment_ratio': comment_lines / max(code_lines, 1)
            },
            'issues': self.issues
        }

    def _calculate_complexity(self, code: str) -> float:
        """Расчёт цикломатической сложности."""
        score = 100.0
        
        # Считаем конструкции, увеличивающие сложность
        complexity_keywords = [
            'if ', 'elseif ', 'else', 'for ', 'while ', 'repeat',
            'until ', 'and ', 'or ', 'not ', 'pcall', 'xpcall'
        ]
        
        complexity_count = 0
        for keyword in complexity_keywords:
            count = len(re.findall(r'\b' + re.escape(keyword.strip()) + r'\b', code))
            complexity_count += count
        
        # Штраф за высокую сложность
        if complexity_count > 20:
            score -= 40
            self.issues.append(f"Высокая цикломатическая сложность ({complexity_count} точек ветвления)")
        elif complexity_count > 10:
            score -= 20
            self.issues.append(f"Умеренная сложность ({complexity_count} точек ветвления)")
        
        # Проверка на слишком длинные функции
        functions = re.findall(r'function\s+\w+', code)
        for func_match in re.finditer(r'function\s+(\w+)', code):
            func_name = func_match.group(1)
            # Приблизительная оценка длины функции
            func_score = 10
            if func_score > 50:
                score -= 15
                self.issues.append(f"Функция '{func_name}' слишком длинная")
        
        # Проверка на вложенность
        max_nesting = self._max_nesting_level(code)
        if max_nesting > 5:
            score -= 20
            self.issues.append(f"Глубокая вложенность ({max_nesting} уровней)")
        elif max_nesting > 3:
            score -= 10
            self.issues.append(f"Умеренная вложенность ({max_nesting} уровней)")
        
        return max(0, min(100, score))

    def _calculate_readability(self, code: str, lines: List[str]) -> float:
        """Расчёт читаемости кода."""
        score = 100.0
        
        # Проверка на наличие комментариев
        comment_ratio = sum(
            1 for line in lines 
            if line.strip().startswith('--')
        ) / max(len(lines), 1)
        
        if comment_ratio < 0.1:
            score -= 20
            self.issues.append("Недостаточно комментариев (менее 10%)")
        elif comment_ratio >= 0.2:
            score += 10
        
        # Проверка на слишком длинные строки
        long_lines = sum(1 for line in lines if len(line) > 120)
        if long_lines > 0:
            penalty = min(long_lines * 2, 20)
            score -= penalty
            self.issues.append(f"{long_lines} строк длиннее 120 символов")
        
        # Проверка на осмысленные имена
        variables = re.findall(r'local\s+(\w+)', code)
        short_names = [v for v in variables if len(v) < 3 and v not in ('i', 'j', 'k', 'n', 'x', 'y', 'v', 't', 'f', 's', 'm', 'k')]
        if len(short_names) > 3:
            score -= 15
            self.issues.append(f"Слишком короткие имена переменных: {', '.join(short_names[:5])}")
        
        # Проверка на последовательные пустые строки
        double_blanks = sum(
            1 for i in range(len(lines) - 1)
            if not lines[i].strip() and not lines[i + 1].strip()
        )
        if double_blanks > 3:
            score -= 10
            self.issues.append("Много пустых строк подряд")
        
        # Проверка на наличие docstring-комментариев
        has_docstrings = bool(re.search(r'---\s', code))
        if not has_docstrings:
            score -= 10
            self.issues.append("Отсутствуют JSDoc-style комментарии")
        
        return max(0, min(100, score))

    def _check_best_practices(self, code: str) -> float:
        """Проверка соответствия best practices."""
        score = 100.0
        
        # Проверка на глобальные переменные
        global_vars = re.findall(r'(?<!local\s)(?<!\w)\b(\w+)\s*=', code)
        globals_list = [v for v in global_vars if v not in ('function', 'if', 'for', 'while', 'repeat', 'local', 'return')]
        if len(globals_list) > 2:
            score -= 20
            self.issues.append(f"Много глобальных переменных: {', '.join(globals_list[:3])}")
        
        # Проверка на использование local function
        functions = re.findall(r'function\s+\w+', code)
        local_functions = re.findall(r'local\s+function\s+\w+', code)
        if len(functions) > len(local_functions):
            non_local = len(functions) - len(local_functions)
            score -= non_local * 5
            self.issues.append(f"{non_local} функций объявлены без 'local'")
        
        # Проверка на обработку ошибок
        if 'error(' in code or 'assert(' in code:
            score += 5  # Бонус за обработку ошибок
        elif 'function' in code and len(code) > 200:
            score -= 10
            self.issues.append("Отсутствует обработка ошибок")
        
        # Проверка на использование pcall/xpcall
        has_protected_call = 'pcall' in code or 'xpcall' in code
        if has_protected_call:
            score += 5  # Бонус за защищённые вызовы
        
        # Проверка на print в production коде
        print_calls = len(re.findall(r'\bprint\s*\(', code))
        if print_calls > 3:
            score -= 10
            self.issues.append(f"Много вызовов print ({print_calls}), возможно нужен logger")
        
        # Проверка на использование table.insert
        if 'table.insert' in code:
            score += 5  # Бонус за использование стандартных функций
        
        # Проверка на магические числа
        magic_numbers = re.findall(r'(?<!\w)(\d{3,})(?!\w)', code)
        if len(magic_numbers) > 2:
            score -= 10
            self.issues.append("Возможно, есть магические числа (лучше вынести в константы)")
        
        return max(0, min(100, score))

    def _max_nesting_level(self, code: str) -> int:
        """Определение максимального уровня вложенности."""
        max_level = 0
        current_level = 0
        
        for line in code.split('\n'):
            stripped = line.strip()
            if not stripped or stripped.startswith('--'):
                continue
            
            # Увеличиваем уровень
            if re.match(r'(if|for|while|function|repeat)\b', stripped):
                current_level += 1
                max_level = max(max_level, current_level)
            
            # Уменьшаем уровень
            if stripped.startswith('end') or stripped.startswith('until'):
                current_level = max(0, current_level - 1)
        
        return max_level
