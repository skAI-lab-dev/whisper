# BPMN Assistant - Клон с OpenAI

Это клон репозитория [BPMN Assistant](https://github.com/jtlicardo/bpmn-assistant) с настроенным OpenAI API ключом.

## 🚀 Быстрый старт

### Запуск приложения

1. **Запуск через Docker Compose:**
   ```bash
   cd bpmn-assistant
   docker-compose up -d
   ```

2. **Доступ к приложению:**
   - Веб-интерфейс: http://localhost:8080
   - API: http://localhost:8000
   - Layout Server: http://localhost:3001

### Проверка работы

1. **Проверка API:**
   ```bash
   curl -X GET http://localhost:8000/
   ```

2. **Проверка доступных провайдеров:**
   ```bash
   curl -X POST http://localhost:8000/available_providers \
     -H "Content-Type: application/json" \
     -d '{"api_keys": {}}'
   ```

3. **Создание BPMN диаграммы:**
   ```bash
   curl -X POST http://localhost:8000/modify \
     -H "Content-Type: application/json" \
     -d '{
       "model": "gpt-4.1",
       "api_keys": {},
       "process": null,
       "message_history": [
         {
           "role": "user",
           "content": "Создай простой процесс обработки заказа"
         }
       ]
     }'
   ```

## 🔧 Конфигурация

### OpenAI API ключ
API ключ можно настроить в файле `.env` или передать через интерфейс приложения:
```
OPENAI_API_KEY=your_api_key_here
```

### Поддерживаемые модели OpenAI
- `gpt-5` - GPT-5
- `gpt-5-mini` - GPT-5 Mini  
- `gpt-4.1` - GPT-4.1 (рекомендуется)

## 📋 Основные функции

1. **Глубокий анализ процессов** - Анализирует описания процессов и задает уточняющие вопросы
2. **Создание диаграмм** - Генерирует BPMN диаграммы на основе детальных описаний
3. **Редактирование диаграмм** - Изменяет BPMN диаграммы по запросу пользователя
4. **Интерпретация диаграмм** - Предоставляет текстовые описания BPMN диаграмм
5. **Drag-and-drop** - Пользователи могут перетаскивать BPMN файлы в редактор
6. **Поддержка изображений** - Загрузка изображений для создания или изменения BPMN процессов

## 🧠 Умный анализ процессов

Система теперь **НЕ создает диаграммы сразу**, а сначала анализирует описание и задает уточняющие вопросы:

### Пример работы:
**Пользователь**: "Бухгалтер отправляет email для подтверждения"

**Система**: "Я понимаю, что вы хотите создать процесс, но мне нужно больше деталей. Пожалуйста, уточните:
- Кому бухгалтер отправляет email?
- Что именно нужно подтвердить?
- Сколько времени дается на подтверждение?
- Что происходит, если подтверждение не получено в срок?
- Кто еще участвует в этом процессе?"

## 🛠 Управление контейнерами

### Остановка приложения
```bash
docker-compose down
```

### Перезапуск приложения
```bash
docker-compose restart
```

### Просмотр логов
```bash
docker-compose logs -f
```

### Пересборка контейнеров
```bash
docker-compose up --build -d
```

## 📁 Структура проекта

```
bpmn-assistant/
├── src/
│   ├── bpmn_assistant/     # Backend API (Python/FastAPI)
│   ├── bpmn_frontend/      # Frontend (Vue.js)
│   └── bpmn_layout_server/ # Layout Server (Node.js)
├── docker-compose.yml      # Docker конфигурация
└── .env                    # Переменные окружения
```

## 🔍 API Endpoints

- `GET /` - Health check
- `POST /available_providers` - Получить доступные провайдеры
- `POST /analyze` - **НОВЫЙ** - Глубокий анализ процесса с уточняющими вопросами
- `POST /modify` - Создать или изменить BPMN процесс (теперь с умным анализом)
- `POST /determine_intent` - Определить намерение пользователя
- `POST /talk` - Диалог с ассистентом
- `POST /bpmn_to_json` - Конвертировать BPMN XML в JSON

### Новый endpoint: `/analyze`
```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4.1",
    "api_keys": {},
    "message_history": [
      {
        "role": "user",
        "content": "Бухгалтер отправляет email для подтверждения"
      }
    ]
  }'
```

**Ответ**: `{"analysis": "Уточняющие вопросы для глубокого анализа процесса..."}`

## ⚠️ Ограничения

- AI ассистент не "видит" ручные изменения в диаграмме
- Пуллы и дорожки не поддерживаются из-за ограничений библиотеки BPMN Auto Layout

## 📞 Поддержка

При возникновении проблем:
1. Проверьте логи: `docker-compose logs`
2. Убедитесь, что все контейнеры запущены: `docker-compose ps`
3. Проверьте доступность API: `curl http://localhost:8000/`

---

**Приложение успешно настроено и готово к использованию!** 🎉
