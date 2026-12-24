# Mas_vis

Приложение для визуального контроля изделий.

## Требования

- Python 3.12+

## Установка для разработки

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

## Проверки

```bash
pytest
ruff check .
mypy src
```

## Структура

- `src/mas_vis/domain/` — предметная модель приложения.
- `tests/unit/domain/` — модульные тесты Domain Layer.

Архитектурные слои `application`, `infrastructure` и `presentation`
будут добавлены на соответствующих этапах разработки.
