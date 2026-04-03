"""
Простой веб-интерфейс на чистом Python (без npm/Node.js).
Запускается одной командой: python src/web_app.py
"""
import os
import sys
import json
import asyncio
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import parse_qs
import threading

sys.path.insert(0, str(Path(__file__).parent))

from agent import LuaCodeAgent
from validator import LuaValidator
from quality import LuaCodeQuality
from semantic_checker import LuaSemanticChecker

# Глобальные инстансы
validator = LuaValidator()
quality_checker = LuaCodeQuality()
semantic_checker = LuaSemanticChecker()
agent = None

# HTML шаблон
HTML_PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LocalScript — Генерация Lua-кода</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 2rem;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        header {
            text-align: center;
            color: white;
            margin-bottom: 2rem;
        }
        header h1 {
            font-size: 2.5rem;
            margin-bottom: 0.5rem;
        }
        header p {
            opacity: 0.8;
        }
        .grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1.5rem;
        }
        @media (max-width: 768px) {
            .grid { grid-template-columns: 1fr; }
        }
        .card {
            background: white;
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .card h2 {
            font-size: 1.25rem;
            margin-bottom: 1rem;
            color: #1a202c;
        }
        textarea {
            width: 100%;
            min-height: 150px;
            padding: 0.75rem;
            border: 2px solid #e2e8f0;
            border-radius: 8px;
            font-family: 'Monaco', 'Consolas', monospace;
            font-size: 0.9rem;
            resize: vertical;
            transition: border-color 0.2s;
        }
        textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        button {
            width: 100%;
            padding: 0.75rem 1.5rem;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            margin-top: 1rem;
            transition: all 0.2s;
        }
        button:hover:not(:disabled) {
            background: #5568d3;
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        }
        button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .examples {
            display: grid;
            gap: 0.5rem;
            margin-top: 1rem;
        }
        .example-btn {
            padding: 0.75rem;
            background: #f7fafc;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            text-align: left;
            cursor: pointer;
            transition: all 0.2s;
        }
        .example-btn:hover {
            background: #edf2f7;
            border-color: #667eea;
        }
        .example-btn strong {
            display: block;
            font-size: 0.9rem;
            margin-bottom: 0.25rem;
        }
        .example-btn small {
            color: #718096;
            font-size: 0.8rem;
        }
        .output {
            background: #1a202c;
            color: #e2e8f0;
            border-radius: 8px;
            overflow: hidden;
        }
        .output pre {
            padding: 1rem;
            overflow-x: auto;
            font-family: 'Monaco', 'Consolas', monospace;
            font-size: 0.85rem;
            line-height: 1.6;
            max-height: 400px;
            overflow-y: auto;
        }
        .status {
            padding: 0.75rem 1rem;
            border-radius: 8px;
            margin-bottom: 1rem;
            display: none;
        }
        .status.success {
            background: #c6f6d5;
            color: #22543d;
            display: block;
        }
        .status.error {
            background: #fed7d7;
            color: #742a2a;
            display: block;
        }
        .status.loading {
            background: #bee3f8;
            color: #2c5282;
            display: block;
        }
        .metrics {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 1rem;
            margin-top: 1rem;
        }
        .metric {
            background: #f7fafc;
            padding: 1rem;
            border-radius: 8px;
            text-align: center;
        }
        .metric-value {
            font-size: 2rem;
            font-weight: bold;
            color: #667eea;
        }
        .metric-label {
            font-size: 0.85rem;
            color: #718096;
            margin-top: 0.25rem;
        }
        .tabs {
            display: flex;
            gap: 0.5rem;
            margin-bottom: 1rem;
        }
        .tab {
            padding: 0.5rem 1rem;
            background: #f7fafc;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.9rem;
        }
        .tab.active {
            background: #667eea;
            color: white;
            border-color: #667eea;
        }
        .tab-content {
            display: none;
        }
        .tab-content.active {
            display: block;
        }
        .issues {
            list-style: none;
        }
        .issues li {
            padding: 0.5rem;
            margin-bottom: 0.5rem;
            background: #fffaf0;
            border-left: 3px solid #ed8936;
            border-radius: 4px;
            font-size: 0.85rem;
        }
        .check-item {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.5rem;
            margin-bottom: 0.5rem;
            background: #f7fafc;
            border-radius: 6px;
        }
        .check-item.pass {
            background: #c6f6d5;
        }
        .check-item.fail {
            background: #fed7d7;
        }
        .spinner {
            display: inline-block;
            width: 1rem;
            height: 1rem;
            border: 2px solid #e2e8f0;
            border-top-color: #667eea;
            border-radius: 50%;
            animation: spin 0.6s linear infinite;
            margin-right: 0.5rem;
        }
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        .hidden { display: none; }
        footer {
            text-align: center;
            color: white;
            margin-top: 2rem;
            opacity: 0.8;
            font-size: 0.9rem;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🚀 LocalScript</h1>
            <p>Автономная генерация production-ready Lua-кода</p>
        </header>

        <div class="grid">
            <!-- Левая панель - Ввод -->
            <div>
                <div class="card">
                    <h2>📝 Описание задачи</h2>
                    <textarea id="prompt" placeholder="Опишите какой Lua-код нужно сгенерировать..."></textarea>
                    <button id="generateBtn" onclick="generate()">⚡ Сгенерировать код</button>
                    <div id="status" class="status"></div>
                </div>

                <div class="card" style="margin-top: 1.5rem;">
                    <h2>💡 Примеры</h2>
                    <div class="examples">
                        <div class="example-btn" onclick="useExample('Сортировка пузырьком с оптимизацией: ранний выход если массив отсортирован')">
                            <strong>Сортировка пузырьком</strong>
                            <small>С оптимизацией раннего выхода</small>
                        </div>
                        <div class="example-btn" onclick="useExample('Модуль для чтения и валидации JSON конфигурации с обработкой ошибок и значениями по умолчанию')">
                            <strong>JSON конфигурация</strong>
                            <small>Чтение, парсинг, валидация</small>
                        </div>
                        <div class="example-btn" onclick="useExample('Модуль логирования с уровнями DEBUG/INFO/WARN/ERROR, форматированием с timestamp и ротацией файлов')">
                            <strong>Логгер</strong>
                            <small>Уровни, ротация, форматирование</small>
                        </div>
                        <div class="example-btn" onclick="useExample('ООП класс LinkedList с metatable: методы append, remove, find, length и итератор')">
                            <strong>Связанный список</strong>
                            <small>ООП с metatable</small>
                        </div>
                        <div class="example-btn" onclick="useExample('ПуPool воркеров с coroutine: создание N воркеров, отправка задач, graceful shutdown')">
                            <strong>Пул воркеров</strong>
                            <small>Coroutine параллелизм</small>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Правая панель - Результат -->
            <div>
                <div class="card">
                    <h2>📤 Результат</h2>
                    
                    <div id="placeholder" style="text-align: center; padding: 3rem; color: #a0aec0;">
                        <div style="font-size: 4rem; margin-bottom: 1rem;">💻</div>
                        <p>Введите описание и нажмите "Сгенерировать код"</p>
                    </div>

                    <div id="result" class="hidden">
                        <div class="tabs">
                            <div class="tab active" onclick="switchTab('code')">Код</div>
                            <div class="tab" onclick="switchTab('validation')">Валидация</div>
                            <div class="tab" onclick="switchTab('quality')">Качество</div>
                        </div>

                        <div id="code" class="tab-content active">
                            <div class="output">
                                <pre id="codeOutput"></pre>
                            </div>
                            <button onclick="copyCode()" style="margin-top: 0.5rem; width: auto; padding: 0.5rem 1rem; font-size: 0.9rem;">📋 Копировать</button>
                            <button onclick="downloadCode()" style="margin-top: 0.5rem; margin-left: 0.5rem; width: auto; padding: 0.5rem 1rem; font-size: 0.9rem;">💾 Скачать</button>
                        </div>

                        <div id="validation" class="tab-content">
                            <div id="validationOutput"></div>
                        </div>

                        <div id="quality" class="tab-content">
                            <div class="metrics">
                                <div class="metric">
                                    <div class="metric-value" id="qualityScore">-</div>
                                    <div class="metric-label">Общий балл</div>
                                </div>
                                <div class="metric">
                                    <div class="metric-value" id="qualityComplexity">-</div>
                                    <div class="metric-label">Сложность</div>
                                </div>
                                <div class="metric">
                                    <div class="metric-value" id="qualityReadability">-</div>
                                    <div class="metric-label">Читаемость</div>
                                </div>
                                <div class="metric">
                                    <div class="metric-value" id="qualityLines">-</div>
                                    <div class="metric-label">Строк кода</div>
                                </div>
                            </div>
                            <div id="qualityIssues" style="margin-top: 1rem;"></div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <footer>
            <p>LocalScript — Все данные обрабатываются локально</p>
        </footer>
    </div>

    <script>
        let currentCode = '';

        function useExample(text) {
            document.getElementById('prompt').value = text;
        }

        function setStatus(type, message) {
            const status = document.getElementById('status');
            status.className = 'status ' + type;
            status.innerHTML = message;
        }

        async function generate() {
            const prompt = document.getElementById('prompt').value.trim();
            if (!prompt) {
                alert('Введите описание задачи');
                return;
            }

            const btn = document.getElementById('generateBtn');
            btn.disabled = true;
            btn.innerHTML = '<span class="spinner"></span> Генерация...';
            setStatus('loading', '<span class="spinner"></span> Подключение к агенту...');

            try {
                const response = await fetch('/api/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        description: prompt,
                        use_local: false,
                        max_retries: 3
                    })
                });

                const data = await response.json();
                
                if (data.success) {
                    currentCode = data.code;
                    showResult(data);
                    setStatus('success', '✅ Код успешно сгенерирован за ' + data.attempts + ' попыток');
                } else {
                    setStatus('error', '❌ Ошибка: ' + (data.error || 'Неизвестная ошибка'));
                }
            } catch (error) {
                setStatus('error', '❌ Ошибка соединения: ' + error.message);
            } finally {
                btn.disabled = false;
                btn.innerHTML = '⚡ Сгенерировать код';
            }
        }

        function showResult(data) {
            document.getElementById('placeholder').classList.add('hidden');
            document.getElementById('result').classList.remove('hidden');

            // Код
            document.getElementById('codeOutput').textContent = data.code;

            // Валидация
            let validationHtml = '';
            if (data.validation) {
                if (data.validation.syntax) {
                    const syn = data.validation.syntax;
                    validationHtml += '<div class="check-item ' + (syn.valid ? 'pass' : 'fail') + '">';
                    validationHtml += '<strong>Синтаксис:</strong> ' + (syn.valid ? '✓' : '✗') + ' ' + syn.message;
                    validationHtml += '</div>';
                }
                if (data.validation.semantic) {
                    for (const [key, val] of Object.entries(data.validation.semantic)) {
                        validationHtml += '<div class="check-item ' + (val.passed ? 'pass' : 'fail') + '">';
                        validationHtml += '<strong>' + key + ':</strong> ' + val.message;
                        validationHtml += '</div>';
                    }
                }
            }
            document.getElementById('validationOutput').innerHTML = validationHtml;

            // Качество
            if (data.quality) {
                document.getElementById('qualityScore').textContent = data.quality.score;
                document.getElementById('qualityComplexity').textContent = data.quality.complexity;
                document.getElementById('qualityReadability').textContent = data.quality.readability;
                document.getElementById('qualityLines').textContent = data.quality.metrics?.code_lines || 0;

                let issuesHtml = '';
                if (data.quality.issues && data.quality.issues.length > 0) {
                    issuesHtml = '<h3 style="margin-bottom: 0.5rem;">Рекомендации:</h3><ul class="issues">';
                    for (const issue of data.quality.issues) {
                        issuesHtml += '<li>' + issue + '</li>';
                    }
                    issuesHtml += '</ul>';
                }
                document.getElementById('qualityIssues').innerHTML = issuesHtml;
            }
        }

        function switchTab(tabName) {
            // Скрыть все
            document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
            document.querySelectorAll('.tab').forEach(el => el.classList.remove('active'));
            
            // Показать нужный
            document.getElementById(tabName).classList.add('active');
            event.target.classList.add('active');
        }

        function copyCode() {
            navigator.clipboard.writeText(currentCode).then(() => {
                alert('Код скопирован!');
            });
        }

        function downloadCode() {
            const blob = new Blob([currentCode], { type: 'text/x-lua' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'generated.lua';
            a.click();
            URL.revokeObjectURL(url);
        }

        // Enter для генерации
        document.getElementById('prompt').addEventListener('keydown', (e) => {
            if (e.ctrlKey && e.key === 'Enter') {
                generate();
            }
        });
    </script>
</body>
</html>
"""

class LocalScriptHandler(SimpleHTTPRequestHandler):
    """HTTP обработчик для веб-интерфейса."""

    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode('utf-8'))
        else:
            super().do_GET()

    def do_POST(self):
        if self.path == '/api/generate':
            self.handle_generate()
        elif self.path == '/api/validate':
            self.handle_validate()
        else:
            self.send_error(404)

    def handle_generate(self):
        """Обработка запроса на генерацию."""
        global agent
        
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            description = data.get('description', '')
            if not description:
                self.send_json({'success': False, 'error': 'Пустое описание'})
                return

            # Создаём агент если нет
            if agent is None:
                agent = LuaCodeAgent(use_local=False, max_retries=3)
            
            # Запускаем генерацию
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(agent.generate(description))
            finally:
                loop.close()
            
            # Валидация и качество
            validation = None
            quality = None
            
            if result.get('success') and result.get('code'):
                is_valid, msg = validator.validate_syntax(result['code'])
                validation = {
                    'syntax': {'valid': is_valid, 'message': msg},
                    'semantic': semantic_checker.check(result['code'])
                }
                quality = quality_checker.analyze(result['code'])
            
            response = {
                'success': result.get('success', False),
                'code': result.get('code'),
                'error': result.get('error'),
                'attempts': result.get('attempts', 1),
                'validation': validation,
                'quality': quality
            }
            
            self.send_json(response)
            
        except Exception as e:
            self.send_json({
                'success': False,
                'error': str(e)
            })

    def handle_validate(self):
        """Обработка запроса на валидацию."""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            code = data.get('code', '')
            is_valid, msg = validator.validate_syntax(code)
            semantic = semantic_checker.check(code)
            quality = quality_checker.analyze(code)
            
            self.send_json({
                'syntax': {'valid': is_valid, 'message': msg},
                'semantic': semantic,
                'quality': quality
            })
        except Exception as e:
            self.send_json({'error': str(e)})

    def send_json(self, data):
        """Отправка JSON ответа."""
        self.send_response(200)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def do_OPTIONS(self):
        """CORS preflight."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        """Логирование."""
        print(f"[Web] {args[0]}")


def run_server(port=8080):
    """Запуск веб-сервера."""
    server = HTTPServer(('0.0.0.0', port), LocalScriptHandler)
    print(f"\n{'='*60}")
    print(f"🚀 LocalScript Web UI")
    print(f"{'='*60}")
    print(f"📡 Сервер запущен: http://localhost:{port}")
    print(f"📝 Откройте браузер и перейдите по ссылке выше")
    print(f"⏹  Для остановки нажмите Ctrl+C")
    print(f"{'='*60}\n")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n⏹  Остановка сервера...")
        server.shutdown()


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='LocalScript Web UI')
    parser.add_argument('--port', type=int, default=8080, help='Порт сервера')
    args = parser.parse_args()
    
    run_server(port=args.port)
