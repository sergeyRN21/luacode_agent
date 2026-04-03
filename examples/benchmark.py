"""
Benchmark suite для LocalScript.
Примеры генерации Lua-кода с оценкой качества.
"""
import asyncio
import json
import time
from pathlib import Path
from typing import List, Dict, Any

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from agent import LuaCodeAgent
from validator import LuaValidator
from quality import LuaCodeQuality
from semantic_checker import LuaSemanticChecker


# Benchmark примеры
BENCHMARK_EXAMPLES = [
    {
        "id": "bubble_sort",
        "title": "Сортировка пузырьком",
        "description": "Функция сортировки массива пузырьком с оптимизацией: ранний выход если массив отсортирован, подсчёт итераций",
        "expected_features": ["local function", "for", "if", "swap", "return"]
    },
    {
        "id": "json_config",
        "title": "JSON конфигурация",
        "description": "Модуль для чтения, парсинга и валидации JSON конфигурации с обработкой ошибок и значениями по умолчанию",
        "expected_features": ["local M", "io.open", "pcall", "return M"]
    },
    {
        "id": "logger",
        "title": "Модуль логирования",
        "description": "Модуль логирования с уровнями DEBUG/INFO/WARN/ERROR, форматированием с timestamp, ротацией файлов по размеру",
        "expected_features": ["local M", "os.date", "io.open", "return M"]
    },
    {
        "id": "linked_list",
        "title": "Связанный список",
        "description": "ООП класс LinkedList с metatable: методы append, remove, find, length, и итератор для обхода",
        "expected_features": ["metatable", "__index", "local function", "return"]
    },
    {
        "id": "http_router",
        "title": "HTTP роутер",
        "description": "Простой HTTP роутер: регистрация routes (GET/POST/PUT/DELETE), middleware, извлечение параметров из URL",
        "expected_features": ["local M", "function", "return M"]
    },
    {
        "id": "worker_pool",
        "title": "Пул воркеров",
        "description": "Пул воркеров с coroutine: создание N воркеров, отправка задач, graceful shutdown, обработка ошибок",
        "expected_features": ["coroutine", "local function", "pcall"]
    }
]


class BenchmarkRunner:
    """Запуск benchmark suite."""

    def __init__(self, use_local: bool = False):
        self.agent = LuaCodeAgent(use_local=use_local, max_retries=3)
        self.validator = LuaValidator()
        self.quality = LuaCodeQuality()
        self.semantic = LuaSemanticChecker()

    async def run_single(self, example: Dict[str, Any]) -> Dict[str, Any]:
        """Запуск одного примера."""
        print(f"\n{'='*60}")
        print(f"Running: {example['title']}")
        print(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            # Генерация
            result = await self.agent.generate(example['description'])
            generation_time = time.time() - start_time
            
            if not result['success'] or not result['code']:
                return {
                    'id': example['id'],
                    'title': example['title'],
                    'success': False,
                    'error': result.get('error'),
                    'generation_time': generation_time,
                    'attempts': result.get('attempts', 0)
                }
            
            code = result['code']
            
            # Валидация
            is_valid, syntax_msg = self.validator.validate_syntax(code)
            
            # Семантика
            semantic_result = self.semantic.check(code)
            
            # Качество
            quality_result = self.quality.analyze(code)
            
            # Проверка ожидаемых фич
            features_found = sum(
                1 for feature in example['expected_features']
                if feature in code
            )
            features_score = features_found / len(example['expected_features'])
            
            return {
                'id': example['id'],
                'title': example['title'],
                'success': True,
                'generation_time': round(generation_time, 2),
                'attempts': result.get('attempts', 1),
                'syntax_valid': is_valid,
                'syntax_message': syntax_msg,
                'semantic_checks': len(semantic_result),
                'quality_score': quality_result['score'],
                'quality_complexity': quality_result['complexity'],
                'quality_readability': quality_result['readability'],
                'lines_of_code': quality_result['metrics']['code_lines'],
                'comment_lines': quality_result['metrics']['comment_lines'],
                'features_found': features_found,
                'features_total': len(example['expected_features']),
                'features_score': round(features_score, 2),
                'issues': quality_result['issues']
            }
            
        except Exception as e:
            return {
                'id': example['id'],
                'title': example['title'],
                'success': False,
                'error': str(e),
                'generation_time': time.time() - start_time
            }

    async def run_all(self) -> List[Dict[str, Any]]:
        """Запуск всех примеров."""
        results = []
        
        print("\n" + "="*60)
        print("LocalScript Benchmark Suite")
        print("="*60)
        print(f"Total examples: {len(BENCHMARK_EXAMPLES)}")
        
        for example in BENCHMARK_EXAMPLES:
            result = await self.run_single(example)
            results.append(result)
        
        # Сводка
        self.print_summary(results)
        
        return results

    def print_summary(self, results: List[Dict[str, Any]]):
        """Печать сводки."""
        print("\n" + "="*60)
        print("SUMMARY")
        print("="*60)
        
        successful = [r for r in results if r.get('success')]
        failed = [r for r in results if not r.get('success')]
        
        print(f"\n✓ Successful: {len(successful)}/{len(results)}")
        if failed:
            print(f"✗ Failed: {len(failed)}")
            for r in failed:
                print(f"  - {r['title']}: {r.get('error', 'unknown')}")
        
        if successful:
            avg_quality = sum(r['quality_score'] for r in successful) / len(successful)
            avg_time = sum(r['generation_time'] for r in successful) / len(successful)
            avg_features = sum(r['features_score'] for r in successful) / len(successful)
            
            print(f"\nAverage Quality Score: {avg_quality:.1f}/100")
            print(f"Average Generation Time: {avg_time:.2f}s")
            print(f"Average Features Coverage: {avg_features*100:.1f}%")
            
            print("\nPer-example results:")
            for r in successful:
                print(f"  {r['title']}:")
                print(f"    Quality: {r['quality_score']}/100")
                print(f"    Time: {r['generation_time']}s")
                print(f"    Features: {r['features_found']}/{r['features_total']}")
                print(f"    Lines: {r['lines_of_code']}")
                if r['issues']:
                    print(f"    Issues: {len(r['issues'])}")


async def main():
    """Запуск benchmark."""
    import argparse
    
    parser = argparse.ArgumentParser(description='LocalScript Benchmark')
    parser.add_argument('--local', action='store_true', help='Use local model')
    parser.add_argument('--output', type=str, help='Save results to JSON file')
    args = parser.parse_args()
    
    runner = BenchmarkRunner(use_local=args.local)
    results = await runner.run_all()
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"\nResults saved to: {args.output}")


if __name__ == '__main__':
    asyncio.run(main())
