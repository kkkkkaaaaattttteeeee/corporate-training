# corporate-training

[![CI/CD](https://github.com/kkkkkaaaaattttteeeee/corporate-training/actions/workflows/pipeline.yml/badge.svg)](https://github.com/kkkkkaaaaattttteeeee/corporate-training/actions/workflows/pipeline.yml)

РГЗ по дисциплине «Разработка программных приложений».

**Вариант 10. Корпоративное обучение.**

## Описание приложения

Приложение предназначено для управления заявками на корпоративное
обучение сотрудников.

Основные возможности:

- создание и рассмотрение заявок на обучение;
- согласование дат обучения и проверка бюджета;
- направление заявок в учебный центр;
- обработка результатов зачисления;
- сохранение истории действий;
- разграничение доступных действий по ролям.

## Используемые технологии

- Python 3.12
- FastAPI
- SQLAlchemy
- PostgreSQL 16
- Docker и Docker Compose
- pytest
- GitHub Actions

## Запуск приложения

Для запуска необходимы Docker и Docker Compose.

Создать в корневом каталоге проекта файл `.env` и указать пароль
базы данных.

Запустить приложение:

```bash
docker compose up -d --build
```

После запуска доступны:

- [Документация API (Swagger UI)](http://localhost:8000/docs)
- [Проверка работоспособности](http://localhost:8000/health)

Остановить приложение:

```bash
docker compose down
```

## Документация

- [BPMN-модель бизнес-процесса](docs/training-process.png)
- [Диаграмма состояний](docs/state-diagram.png)
- [Таблица переходов](docs/transitions.md)