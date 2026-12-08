# Журнал выполнения проекта

Автор: Жаренов Константин

## 1. Рабочее окружение

| Компонент | Значение |
|---|---|
| ОС | macOS |
| Архитектура | ARM64 |
| Редактор | Visual Studio Code |
| Терминал | zsh |
| Python | 3.12.16 |
| Окружение | Conda, f1-pace-api |
| Git | 2.55.0 |
| Docker Engine | 29.10.1 |
| Docker Compose | 5.8.1 |

## 2. Подготовка и разработка

| Команда или действие | Результат |
|---|---|
| git clone | Получен исходный проект F1 Pace |
| git remote rename origin upstream | Сохранена связь с исходным репозиторием |
| conda activate f1-pace-api | Активировано отдельное окружение |
| python --version | Python 3.12.16 |
| python -m pip install -r requirements.txt | Установлены зависимости |
| python -m uvicorn app.main:app --reload | API запущен локально |
| GET /health | HTTP 200 |
| POST /pace | Корректный расчёт темпа |
| Некорректный POST /pace | HTTP 422 после исправления |

## 3. Автоматические проверки

| Команда | Результат |
|---|---|
| python -m pytest -v | 15 тестов пройдено в финальной версии |
| ruff check app tests --fix | Исправлены замечания |
| ruff format app tests | Код отформатирован |
| ruff check app tests | Ошибок нет |
| gitleaks git --log-opts="--all" --redact . | Секреты не обнаружены при проверке 07.12 |
| gitleaks dir --redact . | Секреты не обнаружены при проверке 07.12 |

## 4. Контейнеризация

| Команда | Результат |
|---|---|
| docker info | Docker Engine доступен |
| docker compose config | Конфигурация корректна |
| docker compose up --build -d | Сборка и запуск сервисов |
| docker compose ps | API healthy |
| docker compose logs api | Получены журналы приложения |
| docker images f1-pace-api | Локальный образ доступен |
| docker compose down | Контейнеры остановлены |

## 5. CI/CD и публикация

| Действие | Результат |
|---|---|
| Создание feature-веток | Изменения изолированы |
| Pull Request | Автоматический запуск CI |
| Намеренная ошибка в тесте | CI завершился неуспешно |
| Исправление теста | CI успешно пройден |
| Публикация тега v0.1.0 | Образ опубликован в GHCR |
| Публикация тега v0.2.0 | Стабильный образ опубликован |
| docker pull ghcr.io/ka1zed/f1-pace-api:v0.2.0 | Скачивание без авторизации подтверждено |
| Запуск опубликованного образа | /health и /metrics доступны |

## 6. Мониторинг и нагрузка

| Проверка | Результат |
|---|---|
| Prometheus /targets | UP |
| Grafana | Дашборд загружен автоматически |
| Locust: 20 пользователей, 120 секунд | 2337 запросов |
| Неуспешные проверки Locust | 0 |
| Средняя задержка | 6.53 мс |
| p95 | 11 мс |
| Повторное развёртывание из чистого clone | Успешно |

## 7. Доказательства

- [Итоговый отчёт](REPORT.md)
- [История CI](https://github.com/Ka1Zed/f1-pace-api/actions)
- [Результаты Locust](reports/load-test/results_stats.csv)
- [Дашборд Grafana](reports/screenshots/grafana-after-load.png)

Возникшие проблемы и способы их устранения описаны в REPORT.md.

## 8. Расширение проекта — 08.12.2026

| Проверка или эксперимент | Результат |
|---|---|
| Моделирование merge-конфликта | Конфликт разрешён |
| Multi-stage Docker build | Успешная сборка |
| pip-audit | 0 известных уязвимостей |
| Trivy | 243 -> 195 обнаружений |
| Обнаружения с доступным исправлением | 48 -> 0 |
| Автоматическое развёртывание | PASS |
| Идемпотентность | PASS |
| Rollback | PASS |
| promtool и amtool | Конфигурации валидны |
| Контролируемая остановка API | Инцидент обнаружен |
| Alertmanager | firing и resolved доставлены |
| Grafana Alloy и Loki | Сбор журналов подтверждён |
| Grafana | 7 панелей мониторинга |
| pytest | 15 тестов пройдено |
| Security workflow | PASS |
| Test deployment workflow | PASS |

## 9. Повторные проверки — 08.12.2026

После независимого ревью проверена передача имени
Compose-проекта в Alloy:

```bash
docker compose -p audit-check --profile logs config --format json
```

Имя проекта и переменная COMPOSE_PROJECT_NAME
совпали: audit-check. Изменять конфигурацию Alloy
не потребовалось. Проверена конфигурация,
а не сбор журналов отдельным экземпляром.

В сценарий Locust добавлена проверка значений JSON.
Повторный тест: 20 пользователей, 120 секунд,
2348 запросов, 0 проваленных проверок, p95 10 мс.

Предыдущие результаты сохранены без изменений.

[Результаты повторного теста](reports/load-test/recheck-2026-12-08/results_stats.csv).


## 10. Финальный релиз — 08.12.2026

| Проверка | Результат |
|---|---|
| Публикация v0.3.0 | PASS |
| Security и Test deployment | PASS |
| Скачивание без авторизации | PASS |
| Манифест AMD64 и ARM64 | Подтверждён |
| OCI revision и version | Совпадают |
| Развёртывание по digest | PASS |
| GET /health и POST /pace | PASS |
| Метрики и готовность мониторинга | PASS |
| Удаление тестового окружения | PASS |

[Журнал проверки релиза](reports/release/v0.3.0-verification.log).
