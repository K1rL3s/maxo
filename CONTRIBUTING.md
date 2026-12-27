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

Перед отправкой PR убедитесь, что код проходит все проверки.

С помощью `just`:

```bash
just lint          # ruff, black, codespell, slotscheck, bandit
just mypy          # строгая проверка типов
just test          # pytest с покрытием
just butcher-test  # тесты генератора, их гоняет CI
just test-all      # nox - тесты на Python 3.12, 3.13, 3.14
just all           # всё вместе
```

Или напрямую, теми же командами, что и CI:

```bash
uv run ruff check --no-fix .
uv run black --check .
uv run mypy --config-file pyproject.toml
uv run codespell src examples
PYTHONPATH=src uv run slotscheck -m maxo
uv run sphinx-build -b html docs docs/_build/html -W --keep-going -E
uv run bandit -c pyproject.toml src -r
uv run pytest tests/ --cov=src --cov-report=term --cov-report=xml
uv run --group butcher pytest butcher/tests
```

Флаги важны: `ruff` настроен с `fix = true`, поэтому без `--no-fix` он правит файлы вместо проверки, а `bandit` без `-c pyproject.toml` не видит секцию `skips` и падает на собственном коде проекта. По той же причине `just lint` не только проверяет, но и форматирует дерево: рецепты `ruff` и `black` внутри него запускаются без `--check`. Перед PR это удобно, но если нужно именно увидеть, что найдёт CI, ничего не меняя, - берите команды выше.

Если pytest встречает неизвестный маркер или неизвестную настройку в
`[tool.pytest.ini_options]`, он завершает работу с ошибкой. Проверки
`strict_markers` и `strict_config` из `pyproject.toml` действуют и при
запуске `uv run pytest`. В итоговой сводке (`-ra`) видны причины
пропуска тестов.

На Linux, Windows и macOS CI запускает линтеры и собирает документацию на
Python 3.14. Проверка типов и тесты охватывают Python 3.12, 3.13 и 3.14.
На каждой версии CI запускает тесты maxo и генератора в режимах
`lowest-direct` и `highest`.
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

Для локального просмотра соберите HTML командой `just docs`. Чтобы повторить
проверку из `lint.yml`, запустите `just docs -W --keep-going -E`. Sphinx
заново прочитает все страницы. Если он выдаст хотя бы одно предупреждение,
проверка завершится с ошибкой.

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
