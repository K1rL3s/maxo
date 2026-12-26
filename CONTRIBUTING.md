# Руководство для контрибьюторов

## Требования

- Python 3.12, 3.13 или 3.14
- [uv](https://docs.astral.sh/uv/) `0.11.28` - менеджер пакетов. Версия закреплена в `pyproject.toml` через `required-version`, другая версия откажется работать: `uv self update 0.11.28`
- [just](https://github.com/casey/just) - запуск команд (опционально, но рекомендуется)

## Начало работы

1. Сделайте форк и клонируйте репозиторий:

```bash
git clone https://github.com/<ваш-username>/maxo.git
cd maxo
```

2. Установите зависимости для разработки:

```bash
uv sync --all-groups --all-extras
```

Это установит все зависимости: линтеры, тесты, документацию, кодогенерацию и опциональные расширения (`magic_filter`, `dishka`, `redis`, `fastapi`, `preview`).

## Проверка кода

Перед отправкой PR убедитесь, что код проходит все проверки.

`just all` запускает `just lint`, `just mypy` и `just test-all` (nox на Python
3.12, 3.13 и 3.14). Для быстрого прогона pytest на текущем Python используйте
`just test`. Тесты генератора, сборка документации и проверка дистрибутива
запускаются отдельно.

```bash
just all
just butcher-test
just docs -W --keep-going
just check-dist
```

Проверить код и тесты без автоисправлений можно командами из CI.

```bash
uv run ruff check --no-fix .
uv run black --check .
uv run mypy --config-file pyproject.toml
uv run codespell src examples
PYTHONPATH=src uv run slotscheck -m maxo
uv run bandit -c pyproject.toml src -r
uv run pytest tests/ --cov=src --cov-report=term
uv run --group butcher pytest butcher/tests
```

`just lint` меняет файлы через Ruff и Black. У Ruff включено `fix = true`,
поэтому для проверки нужен `--no-fix`. Bandit читает настройки проекта
с флагом `-c pyproject.toml`.

## Стиль кода

- Форматирование: **ruff format** + **black**, 88 символов на строку, двойные кавычки
- Линтер: **ruff** с включённым набором правил `ALL` (подробности в `pyproject.toml`)
- Типизация: **mypy** в строгом режиме (`strict = true`)
- Все публичные API должны иметь аннотации типов

## Кодогенерация

Butcher объединяет `max-swagger.json` и `max-swagger.yaml` из корня проекта.
Сначала сгенерируйте код в отдельной директории.

```bash
just butcher --output-dir .butcher/gen
just butcher-test
```

Сравните результат с `src/maxo/types`, `src/maxo/enums` и
`src/maxo/bot/methods`. Перенесите только изменения контракта.
При генерации прямо в `src/maxo` вы потеряете ручные изменения в этих файлах.

Правила генерации и оверрайды описаны в [`butcher/AGENTS.md`](butcher/AGENTS.md).

## Документация

Документация лежит в `docs/`, собирается Sphinx, пишется на русском языке. Публичные docstring тоже русскоязычные.

```bash
just docs
```

Сборка кладёт результат в `docs/_build/` - это локальный артефакт, не коммитьте его. `docs/pages/changelog.md` генерируется из GitHub Releases при сборке, править его руками не нужно.

Если при сборке справочника Bot API увидите предупреждение
`Transition must be child` или `Transition only valid as child`,
проверьте `_ApiMarkdown` в `docs/conf.py`.
Docutils не допускает узел `transition` внутри описания класса. Поэтому
`_ApiMarkdown` выводит разделитель как `<hr>` в HTML и как `* * *` в тексте.
В блоке кода строка `---` должна остаться без изменений.

## Отправка изменений

1. Создайте ветку от `master`:

```bash
git switch -c feature/название
```

2. Внесите изменения, напишите тесты и убедитесь, что `just all` проходит.

3. Создайте Pull Request в ветку `master`. Заполните шаблон PR: тип изменения, описание, тестовая конфигурация.

`uv.lock` в репозитории игнорируется - не добавляйте его в коммит.

## Кодекс поведения

Участвуя в проекте, вы соглашаетесь с [Кодексом поведения](.github/CODE_OF_CONDUCT.md).
