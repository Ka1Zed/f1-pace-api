
# Инфраструктура F1 Pace API

## 1. Процесс разработки и доставки

```mermaid
flowchart LR
    DEV[Разработчик] --> GIT[GitHub]
    GIT --> PR[Pull Request]
    PR --> CI[GitHub Actions]
    CI --> CHECK{Проверки пройдены?}
    CHECK -->|Нет| DEV
    CHECK -->|Да| MAIN[Main]
    MAIN --> TAG[Git tag]
    TAG --> BUILD[Docker Buildx]
    BUILD --> REG[GHCR]
    REG --> RUN[Среда запуска]
```

## 2. Архитектура приложения

```mermaid
flowchart LR
    CLIENT[HTTP-клиент] --> API[FastAPI]
    LOCUST[Locust] --> API
    API --> VALID[Pydantic]
    VALID --> LOGIC[calculate_pace]
    LOGIC --> RESULT[JSON response]
    API --> METRICS[HTTP metrics]
```

## 3. Инфраструктура исполнения

```mermaid
flowchart TB
    USER[Пользователь]
    subgraph COMPOSE[Docker Compose]
        API[FastAPI :8000]
        PROM[Prometheus :9090]
        GRAF[Grafana :3000]
        PV[(Prometheus volume)]
        GV[(Grafana volume)]

        PROM -->|Scrape /metrics| API
        GRAF -->|PromQL| PROM
        PROM --> PV
        GRAF --> GV
    end
    USER --> API
    USER --> GRAF
```

## 4. Наблюдаемость и обратная связь

```mermaid
flowchart LR
    API[REST API] --> LOGS[Журналы Uvicorn]
    API --> METRICS[Counter и Histogram]
    METRICS --> PROM[Prometheus]
    PROM --> GRAF[Grafana]
    LOGS --> ANALYSIS[Анализ отклонений]
    GRAF --> ANALYSIS
    ANALYSIS --> DEV[Разработчик]
    DEV --> GIT[Изменения в Git]
```

## 5. Выбор инструментов

| Задача | Инструмент |
|---|---|
| Управление версиями | Git и GitHub |
| Подготовка окружения | Python и pip |
| Проверка функциональности | pytest |
| Статический анализ | Ruff |
| Поиск секретов | Gitleaks |
| Автоматизация проверок | GitHub Actions |
| Упаковка приложения | Docker |
| Управление сервисами | Docker Compose |
| Хранение образов | GHCR |
| Сбор метрик | Prometheus |
| Визуализация | Grafana |
| Нагрузочное тестирование | Locust |

Сервисы работают в общей сети Docker Compose.
Данные мониторинга хранятся в именованных томах.
Внешние порты привязаны к localhost.

База данных не требуется, поскольку API обрабатывает
переданные времена кругов и не хранит пользовательское состояние.

## 6. Расширенная наблюдаемость

```mermaid
flowchart LR
    API[FastAPI] -->|Metrics| PROM[Prometheus]
    PROM -->|Alert rules| AM[Alertmanager]
    AM -->|Webhook| REC[Alert receiver]
    PROM --> GRAF[Grafana]

    API -->|Logs| ALLOY[Grafana Alloy]
    REC -->|Logs| ALLOY
    AM -->|Logs| ALLOY
    PROM -->|Logs| ALLOY

    ALLOY --> LOKI[Loki]
    LOKI --> GRAF
```

Alertmanager отправляет уведомления о недоступности
и восстановлении API.

Alloy и Loki запускаются в отдельном профиле logs.
Данные Loki и состояние Alloy хранятся в именованных томах.
