# Руководство для контрибьюторов

## Требования

- Python 3.12, 3.13 или 3.14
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
uv sync --all-groups --all-extras
```

Это установит все зависимости: линтеры, тесты, документацию, кодогенерацию и опциональные расширения (`magic_filter`, `dishka`, `redis`, `fastapi`, `preview`).

[Dependabot](.github/dependabot.yml) раз в неделю проверяет зависимости Python.
Пакет `uv_build` исключён из автоматических обновлений. Если меняете версию
`uv`, обновите `required-version` и `uv_build` в `pyproject.toml`, параметр
`version` в каждом шаге `astral-sh/setup-uv` и команду установки `uv`
в `.readthedocs.yml`.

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
uv run pytest tests/ --cov=src --cov-report=term --cov-report=xml
uv run --group butcher pytest butcher/tests
```

`just lint` меняет файлы через Ruff и Black. У Ruff включено `fix = true`,
поэтому для проверки нужен `--no-fix`. Bandit читает настройки проекта
с флагом `-c pyproject.toml`.

Если pytest встречает неизвестный маркер или неизвестную настройку в
`[tool.pytest.ini_options]`, он завершает работу с ошибкой. Проверки
`strict_markers` и `strict_config` из `pyproject.toml` действуют и при
запуске `uv run pytest`. В итоговой сводке (`-ra`) видны причины
пропуска тестов.

На Linux, Windows и macOS CI запускает линтеры на Python 3.14. Проверка типов
и тесты охватывают Python 3.12, 3.13 и 3.14. Для каждой версии Python CI
запускает тесты maxo и генератора в режимах `lowest-direct` и `highest`.
Покрытие CI собирает на всех трёх ОС, но только на Linux сохраняет
`coverage.xml` как артефакт и отправляет отчёт в Codecov.

## Стиль кода

- Форматирование: **ruff format** + **black**, 88 символов на строку, двойные кавычки
- Линтер: **ruff** с включённым набором правил `ALL` (подробности в `pyproject.toml`)
- Типы проверяет **mypy** в строгом режиме (`strict = true`). Локально
  `just mypy` использует текущую версию Python.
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

## Подготовка релиза

1. Обновите `project.version` в `pyproject.toml`, `__version__` в
   `src/maxo/__meta__.py` и `version` в [`CITATION.cff`](CITATION.cff).
   Во всех трёх файлах укажите версию из тега без начальной `v`.
2. В поле `date-released` файла `CITATION.cff` укажите дату публикации
   релиза на GitHub в формате `ГГГГ-ММ-ДД`.
3. Из корня репозитория запустите `uv tool run cffconvert --validate`.

## Кодекс поведения

Участвуя в проекте, вы соглашаетесь с [Кодексом поведения](.github/CODE_OF_CONDUCT.md).
