# Руководство для контрибьюторов

Благодарю за интерес к maxo, это руководство поможет вам быстро начать вносить вклад в проект.

## Требования

- Python 3.12+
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
uv sync --all-groups
```

Это установит все зависимости: линтеры, тесты, документацию, кодогенерацию и опциональные расширения (`magic_filter`, `dishka`, `redis`, `fastapi`, `preview`).

## Проверка кода

На текущей версии Python `just test` запускает основные тесты из `tests/` и
показывает покрытие. Для тестов генератора из `butcher/tests` используйте
`just butcher-test`. Обе команды принимают аргументы pytest и работают без
порога покрытия. Например, `just test -k maxo_dialog` запустит тесты диалогов.

Перед отправкой PR запустите `just all`. Команда один раз выполняет `just lint`
и `just mypy`, затем запускает `just test-all`. На этапе `just lint` Ruff и
Black могут изменить файлы.

Команда `just test-all` запускает nox на Python 3.12, 3.13 и 3.14. По умолчанию
nox создаёт новое окружение для каждой версии. Если нужный интерпретатор
недоступен, проверка завершается с ошибкой. В каждой сессии сначала идут
тесты из `tests/`. Они должны покрывать не меньше 90% кода в `src/`. После
успешной проверки nox запускает `butcher/tests`.

В `test.yml` для каждой версии Python есть два задания на Linux,
по одному для `highest` и `lowest-direct`. Каждое запускает одну сессию nox.
Например, `just test-all -s test-3.14 -- --cov-report=xml` выбирает Python 3.14
и сохраняет отчёт в `coverage.xml`. Аргументы после `--` получает только
`pytest tests/`.

Рецепты `just` разбивают аргументы с пробелами на части. В таких случаях
запускайте `uv run nox` вместо `just test-all`. Для выборочной проверки подойдёт
`uv run pytest tests/ -k "test_concurrent_events or test_should_use_resumable"`.

Чтобы проверить минимальные версии прямых зависимостей на всех версиях
Python, запустите `UV_RESOLUTION=lowest-direct just test-all`.

Проверить код и тесты без `just` и автоисправлений можно через `uv`.

```bash
uv run ruff check --no-fix .
uv run black --check .
uv run mypy --config-file pyproject.toml
uv run codespell src examples
PYTHONPATH=src uv run slotscheck -m maxo
uv run bandit -c pyproject.toml src -r
uv run nox
```

У Ruff включено `fix = true`, поэтому для проверки нужен `--no-fix`.
Флаг `-c pyproject.toml` указывает Bandit, где искать список исключений `skips`.

## Стиль кода

- Форматирование: **ruff format** + **black**, 88 символов на строку, двойные кавычки
- Линтер: **ruff** с включённым набором правил `ALL` (подробности в `pyproject.toml`)
- Типизация: **mypy** в строгом режиме (`strict = true`)
- Все публичные API должны иметь аннотации типов

## Кодогенерация

`src/maxo/types`, `src/maxo/enums` и `src/maxo/bot/methods` генерируются из `max-swagger.json` в корне репозитория. Не правьте эти файлы руками: изменения перезапишет следующий прогон генератора.

```bash
just butcher       # регенерация по max-swagger.json
just butcher-test  # тесты самого генератора
```

Правила генерации и оверрайды описаны в [`butcher/AGENTS.md`](butcher/AGENTS.md).

## Документация

Документация лежит в `docs/`, собирается Sphinx, пишется на русском языке. Публичные docstring тоже русскоязычные.

```bash
just docs
```

Сборка кладёт результат в `docs/_build/` - это локальный артефакт, не коммитьте его. `docs/pages/changelog.md` генерируется из GitHub Releases при сборке, править его руками не нужно.

## Отправка изменений

1. Создайте ветку от `master`:

```bash
git checkout -b feature/название   # для нового функционала
git checkout -b fix/название       # для исправлений
```

2. Внесите изменения, напишите тесты и убедитесь, что `just all` проходит.

3. Создайте Pull Request в ветку `master`. Заполните шаблон PR: тип изменения, описание, тестовая конфигурация.

`uv.lock` в репозитории игнорируется - не добавляйте его в коммит.

## Кодекс поведения

Участвуя в проекте, вы соглашаетесь с [Кодексом поведения](.github/CODE_OF_CONDUCT.md).
