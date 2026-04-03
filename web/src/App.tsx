import { useState, useCallback } from 'react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Progress } from '@/components/ui/progress'
import { 
  Code2, 
  Send, 
  CheckCircle2, 
  XCircle, 
  Loader2, 
  Copy, 
  Download,
  Zap,
  Shield,
  Trophy,
  AlertCircle
} from 'lucide-react'

// Types
interface ValidationResult {
  syntax: { valid: boolean; message: string }
  semantic: Record<string, { passed: boolean; message: string }>
  quality: {
    score: number
    complexity: string
    readability: string
    best_practices: string
    metrics: {
      total_lines: number
      code_lines: number
      comment_lines: number
      comment_ratio: number
    }
    issues: string[]
  }
}

interface GenerateResult {
  success: boolean
  code: string | null
  error: string | null
  attempts: number
  validation: ValidationResult | null
  quality: ValidationResult['quality'] | null
}

interface Example {
  title: string
  description: string
}

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function App() {
  const [prompt, setPrompt] = useState('')
  const [loading, setLoading] = useState(false)
  const [status, setStatus] = useState('')
  const [result, setResult] = useState<GenerateResult | null>(null)
  const [copied, setCopied] = useState(false)
  const [examples, setExamples] = useState<Example[]>([
    { title: 'Сортировка пузырьком', description: 'Функция сортировки массива пузырьком с оптимизацией: ранний выход если массив отсортирован' },
    { title: 'JSON конфигурация', description: 'Модуль для чтения, валидации и загрузки JSON конфигурации с обработкой ошибок' },
    { title: 'Логгер', description: 'Модуль логирования с уровнями (DEBUG, INFO, WARN, ERROR), форматированием и ротацией файлов' },
    { title: 'ООП Класс', description: 'Класс LinkedList с методами добавления, удаления, поиска и итерации по списку' },
    { title: 'HTTP Роутер', description: 'Простой HTTP роутер с поддержкой middleware, параметрами в URL и обработкой методов' },
    { title: 'ПуPool воркеров', description: 'Пул воркеров с coroutine для параллельной обработки задач с ограничениемConcurrency' }
  ])

  const handleGenerate = useCallback(async () => {
    if (!prompt.trim()) return

    setLoading(true)
    setStatus('Подключение к агенту...')
    setResult(null)

    try {
      const response = await fetch(`${API_URL}/api/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          description: prompt,
          use_local: false,
          max_retries: 3
        })
      })

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`)
      }

      const data = await response.json()
      setResult(data)
      setStatus('')
    } catch (error) {
      setResult({
        success: false,
        code: null,
        error: error instanceof Error ? error.message : 'Неизвестная ошибка',
        attempts: 0,
        validation: null,
        quality: null
      })
      setStatus('')
    } finally {
      setLoading(false)
    }
  }, [prompt])

  const handleCopy = useCallback(async () => {
    if (result?.code) {
      await navigator.clipboard.writeText(result.code)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }
  }, [result?.code])

  const handleDownload = useCallback(() => {
    if (result?.code) {
      const blob = new Blob([result.code], { type: 'text/x-lua' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'generated.lua'
      a.click()
      URL.revokeObjectURL(url)
    }
  }, [result?.code])

  const handleExampleClick = (example: Example) => {
    setPrompt(example.description)
  }

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-500'
    if (score >= 60) return 'text-yellow-500'
    return 'text-red-500'
  }

  const getScoreBadge = (score: number) => {
    if (score >= 80) return 'success' as const
    if (score >= 60) return 'warning' as const
    return 'destructive' as const
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 dark:from-slate-950 dark:to-slate-900">
      {/* Header */}
      <header className="border-b bg-white/80 backdrop-blur-sm dark:bg-slate-900/80 sticky top-0 z-50">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-500 rounded-lg">
              <Code2 className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold">LocalScript</h1>
              <p className="text-xs text-muted-foreground">AI-генерация Lua-кода</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="success" className="gap-1">
              <Zap className="w-3 h-3" />
              Автономно
            </Badge>
            <Badge variant="outline">v1.0.0</Badge>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 py-8 max-w-7xl">
        <div className="grid lg:grid-cols-2 gap-6">
          {/* Left Panel - Input */}
          <div className="space-y-6">
            {/* Prompt Input */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Send className="w-5 h-5" />
                  Описание задачи
                </CardTitle>
                <CardDescription>
                  Опишите какой Lua-код нужно сгенерировать
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <Textarea
                  placeholder="Например: Функция сортировки массива с обработкой ошибок..."
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  className="min-h-[180px] resize-none font-mono text-sm"
                  disabled={loading}
                />
                
                <Button
                  onClick={handleGenerate}
                  disabled={loading || !prompt.trim()}
                  className="w-full gap-2"
                  size="lg"
                >
                  {loading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      {status || 'Генерация...'}
                    </>
                  ) : (
                    <>
                      <Zap className="w-4 h-4" />
                      Сгенерировать код
                    </>
                  )}
                </Button>

                {loading && (
                  <div className="space-y-2">
                    <div className="flex items-center justify-between text-sm text-muted-foreground">
                      <span>{status}</span>
                    </div>
                    <Progress value={33} className="h-2" />
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Examples */}
            <Card>
              <CardHeader>
                <CardTitle className="text-lg flex items-center gap-2">
                  <Trophy className="w-5 h-5" />
                  Примеры
                </CardTitle>
                <CardDescription>
                  Нажмите для быстрой загрузки
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid gap-2">
                  {examples.map((example, idx) => (
                    <Button
                      key={idx}
                      variant="outline"
                      className="justify-start h-auto py-3 px-4"
                      onClick={() => handleExampleClick(example)}
                      disabled={loading}
                    >
                      <div className="text-left">
                        <div className="font-medium text-sm">{example.title}</div>
                        <div className="text-xs text-muted-foreground line-clamp-1">
                          {example.description}
                        </div>
                      </div>
                    </Button>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Right Panel - Output */}
          <div className="space-y-6">
            {!result && !loading && (
              <Card className="h-[600px] flex items-center justify-center">
                <CardContent className="text-center py-12">
                  <Code2 className="w-16 h-16 mx-auto text-muted-foreground/50 mb-4" />
                  <h3 className="text-lg font-medium mb-2">Результат появится здесь</h3>
                  <p className="text-sm text-muted-foreground">
                    Введите описание и нажмите "Сгенерировать код"
                  </p>
                </CardContent>
              </Card>
            )}

            {result && (
              <>
                {/* Status Card */}
                <Card className={result.success ? 'border-green-500/50' : 'border-red-500/50'}>
                  <CardContent className="pt-6">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        {result.success ? (
                          <CheckCircle2 className="w-6 h-6 text-green-500" />
                        ) : (
                          <XCircle className="w-6 h-6 text-red-500" />
                        )}
                        <div>
                          <div className="font-medium">
                            {result.success ? 'Код сгенерирован' : 'Ошибка генерации'}
                          </div>
                          <div className="text-sm text-muted-foreground">
                            Попыток: {result.attempts}
                          </div>
                        </div>
                      </div>
                      {result.success && result.code && (
                        <div className="flex gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={handleCopy}
                            className="gap-2"
                          >
                            <Copy className="w-4 h-4" />
                            {copied ? 'Скопировано!' : 'Копировать'}
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={handleDownload}
                            className="gap-2"
                          >
                            <Download className="w-4 h-4" />
                            Скачать
                          </Button>
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>

                {result.success && result.code && (
                  <Tabs defaultValue="code" className="w-full">
                    <TabsList className="grid w-full grid-cols-3">
                      <TabsTrigger value="code">Код</TabsTrigger>
                      <TabsTrigger value="validation">Валидация</TabsTrigger>
                      <TabsTrigger value="quality">Качество</TabsTrigger>
                    </TabsList>

                    {/* Code Tab */}
                    <TabsContent value="code" className="mt-4">
                      <Card>
                        <CardContent className="pt-6">
                          <pre className="bg-slate-950 text-slate-50 p-4 rounded-lg overflow-x-auto max-h-[500px] overflow-y-auto">
                            <code className="text-sm font-mono">
                              {result.code}
                            </code>
                          </pre>
                        </CardContent>
                      </Card>
                    </TabsContent>

                    {/* Validation Tab */}
                    <TabsContent value="validation" className="mt-4">
                      <div className="space-y-4">
                        {result.validation && (
                          <>
                            {/* Syntax */}
                            <Card>
                              <CardHeader className="pb-3">
                                <CardTitle className="text-base flex items-center gap-2">
                                  <Shield className="w-4 h-4" />
                                  Синтаксис
                                </CardTitle>
                              </CardHeader>
                              <CardContent>
                                <div className="flex items-center gap-2">
                                  {result.validation.syntax.valid ? (
                                    <Badge variant="success">✓ Пройден</Badge>
                                  ) : (
                                    <Badge variant="destructive">✗ Ошибка</Badge>
                                  )}
                                  <span className="text-sm text-muted-foreground">
                                    {result.validation.syntax.message}
                                  </span>
                                </div>
                              </CardContent>
                            </Card>

                            {/* Semantic */}
                            {result.validation.semantic && (
                              <Card>
                                <CardHeader className="pb-3">
                                  <CardTitle className="text-base flex items-center gap-2">
                                    <CheckCircle2 className="w-4 h-4" />
                                    Семантика
                                  </CardTitle>
                                </CardHeader>
                                <CardContent>
                                  <div className="space-y-2">
                                    {Object.entries(result.validation.semantic).map(([key, value]) => (
                                      <div key={key} className="flex items-start gap-2 py-2 border-b last:border-0">
                                        {value.passed ? (
                                          <CheckCircle2 className="w-4 h-4 text-green-500 mt-0.5 shrink-0" />
                                        ) : (
                                          <AlertCircle className="w-4 h-4 text-yellow-500 mt-0.5 shrink-0" />
                                        )}
                                        <div>
                                          <div className="text-sm font-medium">{key}</div>
                                          <div className="text-xs text-muted-foreground">{value.message}</div>
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                </CardContent>
                              </Card>
                            )}
                          </>
                        )}
                      </div>
                    </TabsContent>

                    {/* Quality Tab */}
                    <TabsContent value="quality" className="mt-4">
                      {result.quality && (
                        <div className="space-y-4">
                          {/* Score */}
                          <Card>
                            <CardContent className="pt-6">
                              <div className="text-center">
                                <div className={`text-5xl font-bold mb-2 ${getScoreColor(result.quality.score)}`}>
                                  {result.quality.score}
                                </div>
                                <Badge variant={getScoreBadge(result.quality.score)} className="text-sm">
                                  {result.quality.score >= 80 ? 'Отлично' : result.quality.score >= 60 ? 'Хорошо' : 'Требует улучшения'}
                                </Badge>
                              </div>
                            </CardContent>
                          </Card>

                          {/* Metrics */}
                          <div className="grid grid-cols-2 gap-4">
                            <Card>
                              <CardContent className="pt-6">
                                <div className="text-sm text-muted-foreground mb-1">Сложность</div>
                                <div className="text-2xl font-bold">{result.quality.complexity}</div>
                              </CardContent>
                            </Card>
                            <Card>
                              <CardContent className="pt-6">
                                <div className="text-sm text-muted-foreground mb-1">Читаемость</div>
                                <div className="text-2xl font-bold">{result.quality.readability}</div>
                              </CardContent>
                            </Card>
                            <Card>
                              <CardContent className="pt-6">
                                <div className="text-sm text-muted-foreground mb-1">Строк кода</div>
                                <div className="text-2xl font-bold">{result.quality.metrics?.code_lines || 0}</div>
                              </CardContent>
                            </Card>
                            <Card>
                              <CardContent className="pt-6">
                                <div className="text-sm text-muted-foreground mb-1">Комментарии</div>
                                <div className="text-2xl font-bold">
                                  {result.quality.metrics?.comment_lines || 0}
                                </div>
                              </CardContent>
                            </Card>
                          </div>

                          {/* Issues */}
                          {result.quality.issues && result.quality.issues.length > 0 && (
                            <Card>
                              <CardHeader className="pb-3">
                                <CardTitle className="text-base">Рекомендации</CardTitle>
                              </CardHeader>
                              <CardContent>
                                <ul className="space-y-2">
                                  {result.quality.issues.map((issue, idx) => (
                                    <li key={idx} className="flex items-start gap-2 text-sm">
                                      <AlertCircle className="w-4 h-4 text-yellow-500 mt-0.5 shrink-0" />
                                      <span>{issue}</span>
                                    </li>
                                  ))}
                                </ul>
                              </CardContent>
                            </Card>
                          )}
                        </div>
                      )}
                    </TabsContent>
                  </Tabs>
                )}

                {/* Error Display */}
                {result.error && (
                  <Card className="border-red-500/50">
                    <CardContent className="pt-6">
                      <div className="flex items-start gap-3">
                        <XCircle className="w-5 h-5 text-red-500 mt-0.5" />
                        <div>
                          <div className="font-medium text-red-500">Ошибка</div>
                          <div className="text-sm text-muted-foreground mt-1">
                            {result.error}
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                )}
              </>
            )}
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t mt-12 py-6 bg-white/50 dark:bg-slate-900/50">
        <div className="container mx-auto px-4 text-center text-sm text-muted-foreground">
          LocalScript — Автономная генерация Lua-кода • Все данные обрабатываются локально
        </div>
      </footer>
    </div>
  )
}
