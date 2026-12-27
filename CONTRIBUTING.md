# Руководство для контрибьюторов

Благодарю за интерес к maxo, это руководство поможет вам быстро начать вносить вклад в проект.

## Требования

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) `0.11.28` - менеджер пакетов. Версия закреплена в `pyproject.toml` через `required-version`, другая версия откажется работать: `uv self update 0.11.28`
- [just](https://github.com/casey/just) - запуск команд (опционально, но рекомендуется).
  В PowerShell запускайте `slotscheck` локально через `just slots`.
  В CI команда с `PYTHONPATH=src` из примера ниже выполняется в Bash на всех ОС.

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

[Dependabot](.github/dependabot.yml) раз в неделю проверяет зависимости Python.
Пакет `uv_build` исключён из автоматических обновлений. Если меняете версию
`uv`, обновите `required-version` и `uv_build` в `pyproject.toml`, параметр
`version` в каждом шаге `astral-sh/setup-uv` и команду установки `uv`
в `.readthedocs.yml`.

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

`just test-all -s test-3.14 -- --cov-report=xml` запускает сессию для
Python 3.14 и сохраняет отчёт в `coverage.xml`. Аргументы после `--`
получает только `pytest tests/`.

Рецепты `just` разбивают аргументы с пробелами на части. В таких случаях
запускайте `uv run --only-group tests nox`. Для выборочной проверки подойдёт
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
uv run --only-group tests nox
```

У Ruff включено `fix = true`, поэтому для проверки нужен `--no-fix`.
Флаг `-c pyproject.toml` указывает Bandit, где искать список исключений `skips`.

Если pytest встречает неизвестный маркер или неизвестную настройку в
`[tool.pytest.ini_options]`, он завершает работу с ошибкой. Проверки
`strict_markers` и `strict_config` из `pyproject.toml` действуют и при
запуске `uv run pytest`. В итоговой сводке (`-ra`) видны причины
пропуска тестов.

На Linux, Windows и macOS CI запускает линтеры на Python 3.14. Проверка типов
и тесты охватывают Python 3.12, 3.13 и 3.14. Для каждой версии Python CI
запускает по одной сессии nox в режимах `lowest-direct` и `highest`.
Покрытие CI собирает на всех трёх ОС, но только на Linux сохраняет
`coverage.xml` как артефакт и отправляет отчёт в Codecov.

## Стиль кода

- Форматирование: **ruff format** + **black**, 88 символов на строку, двойные кавычки
- Линтер: **ruff** с включённым набором правил `ALL` (подробности в `pyproject.toml`)
- Типы проверяет **mypy** в строгом режиме (`strict = true`). Локально
  `just mypy` использует текущую версию Python.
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

## Подготовка релиза

1. Обновите `project.version` в `pyproject.toml`, `__version__` в
   `src/maxo/__meta__.py` и `version` в [`CITATION.cff`](CITATION.cff).
   Во всех трёх файлах укажите версию из тега без начальной `v`.
2. В поле `date-released` файла `CITATION.cff` укажите дату публикации
   релиза на GitHub в формате `ГГГГ-ММ-ДД`.
3. Из корня репозитория запустите `uv tool run cffconvert --validate`.

## Кодекс поведения

Участвуя в проекте, вы соглашаетесь с [Кодексом поведения](.github/CODE_OF_CONDUCT.md).
