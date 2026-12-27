# AGENTS.md - правила разработки maxo для AI-агентов

`maxo` - асинхронный Python-фреймворк для ботов мессенджера MAX
(`https://max.ru`), по API близкий к `aiogram`. Версии проекта и Python - в
`pyproject.toml`.

Инструкции для агентов, docstring'и публичного API и документацию для
пользователей пиши по-русски.

## Источник инструкций

Общие правила для Codex, Cursor, Copilot и Gemini храни в `AGENTS.md`.
Для отдельных подсистем добавляй вложенный `AGENTS.md`, как в `butcher/`.
Рядом с каждым `AGENTS.md` держи симлинк `CLAUDE.md -> AGENTS.md`.
В файлах для отдельных инструментов ссылайся на общие правила.

## Команды

Проект на `uv`, команды в `justfile` (рецепты сами зовут `uv run`).

```bash
uv sync --all-groups   # все extras, иначе падают тесты интеграций
just lint              # ruff + black + codespell + slotscheck + bandit
just mypy
just test -k maxo_dialog
uv run pytest tests/path/test_file.py::test_name -v
```

- `ruff` с `fix = true`, рецепты `just ruff`/`just black` правят файлы. Проверка
  без правок: `uv run ruff check --no-fix .`, `uv run black --check .`. Поэтому
  `lint.yml` зовёт линтеры через `uv run`, не `just`: иначе CI чинил бы найденное
  и зеленел.
- `uv.lock` в `.gitignore`; не коммить без решения мейнтейнера.
- Версия `uv` закреплена в четырёх местах, меняй все: `[tool.uv]
  required-version` (источник правды), `build-system.requires` (`uv_build`),
  вход `version` у `astral-sh/setup-uv` в каждом workflow, `pip install uv==...`
  в `.readthedocs.yml` (без пина RTD поставит свежий, сборка docs упадёт).

## Карта пакета

| Путь                        | Что там                                                          |
|-----------------------------|------------------------------------------------------------------|
| `src/maxo/bot/`             | `Bot`, `default_client`, методы Bot API на `unihttp`, `warm_up` |
| `src/maxo/types/`, `enums/` | Типы и enum MAX Bot API, в основном сгенерированы butcher        |
| `src/maxo/routing/`         | `Dispatcher`, `Router`, observers, filters, middlewares, signals, flags |
| `src/maxo/fsm/`             | `State`, `StatesGroup`, `FSMContext`, storage, isolation, key builders |
| `src/maxo/dialogs/`         | Порт `aiogram_dialog`                                            |
| `src/maxo/transport/`       | Long polling и webhook (engines, adapters, routing, security)    |
| `src/maxo/errors/`          | Общие и API-исключения                                           |
| `src/maxo/integrations/`    | `dishka`, `magic_filter`                                         |
| `src/maxo/utils/`           | Builders, upload, formatting, deeplink/link                      |
| `butcher/`                  | Кодогенерация по свагеру, свой `AGENTS.md`                       |

`maxo.dialogs` и `maxo.transport.webhook` портированы из `aiogram_dialog` и
`aiogram-webhook`: держи совместимость их паттернов.

## Неочевидные механизмы

### Типы

- `_MaxoTypeMetaClass` в `types/base.py` применяет к наследникам `MaxoType`
  `@dataclass(slots=True, kw_only=True)`. Параметр класса `slots=False`
  отключает слоты, явный `__slots__` пропускает декоратор. Для работы
  `super()` передавай `__classcell__` в `type.__new__` и обновляй ссылку
  на класс после `dataclass` (см. `tests/maxo/types/test_base.py`).
- Бота хранят объекты `FacadeMaxoType`, в том числе апдейты MAX
  (`MaxUpdate`), `Message` и `CommentMessage`. У `MaxoType`, `BaseUpdate`,
  `Chat`, `User` и `Callback` свойства `bot` нет.
- Фасады импортируй из `maxo.types.facades`. Это миксины без состояния с
  общей базой `BotMethodsFacade`. Свойства, которые должен предоставить
  класс модели (`bot`, `chat_id`, `message`, `callback`), объявляй в миксине под
  `if TYPE_CHECKING`. Иначе dataclass примет свойство за значение по
  умолчанию. Обычная аннотация требует записи в атрибут, что несовместимо
  со свойствами только для чтения, например `Message.message`.
- `maxo.serialization.get_retort()` возвращает общий экземпляр `Retort`
  из adaptix, `create_retort()` создаёт новый. Поле `_bot` исключено из
  сериализации. Вызов `load` сам по себе бота не привязывает.
- `Bot.call_method` привязывает бота к результату. `Dispatcher.feed_update`
  привязывает его к событию, если бот передан аргументом или есть в
  `workflow_data`. Аргумент имеет приоритет.
- Для ручной привязки используй `maxo.types.bind_bot(obj, bot)` или
  `message.as_(bot)`. Оба меняют объект и вложенные экземпляры
  `FacadeMaxoType` на месте. Передай `None`, чтобы снять привязку.
- `Omitted()` пропускает поле. В теле запроса `None` уходит как `null`,
  а в `Query[...]` заменяется на `Omitted()` в `_omit_none_query_values`.
  Для необязательного поля используй `Omittable[T] = Omitted()`, если
  допустим ещё и `null` - `Omittable[T | None] = Omitted()`.
- Для полей моделей, допускающих пропуск или `null`, butcher генерирует
  свойства `unsafe_<поле>` (например, `unsafe_sender`). При `Omitted()` или
  `None` они выбрасывают `AttributeIsEmptyError`.
- В query-параметрах `serialization.py` преобразует `bool` в
  `"true"`/`"false"`, а элементы `list[str]` и `list[int]` соединяет запятой.
  Время передаёт в миллисекундах, при чтении возвращает `datetime` в UTC.
- Butcher генерирует union-алиасы полиморфных типов. Для каждого нового
  подтипа добавляй класс и его тег в таблицу `serialization.py`, по которой
  строится `TAG_PROVIDERS`. Выбери таблицу по разделу «Новый полиморфный
  подтип» в `butcher/AGENTS.md`.

### Роутинг

```text
Long polling / webhook -> Dispatcher -> Router tree
  -> outer middleware -> filters -> inner middleware -> handler
```

- `Dispatcher` - корневой `Router`. Порядок обхода задаёт `Router.include(...)`.
  Поиск останавливается на первом хендлере, который обработал апдейт.
- Если фильтр observer'а не прошёл, роутер пропускает всё своё поддерево.
  Фильтр хендлера действует только на этот хендлер.
- Фильтры работают с поверхностной копией `ctx`. Только после успешной
  проверки `_run_isolated` в `routing/filters/logic.py` переносит записи
  в общий `ctx`.
- После `SkipHandler` observer пробует следующий хендлер. Если хендлеры
  закончились, observer возвращает `UNHANDLED` и роутер переходит к дочерним.
- `before_startup`, `after_startup`, `before_shutdown`, `after_shutdown` -
  сигналы жизненного цикла. `SignalObserver` вызывает все подходящие хендлеры
  и передаёт сигнал дочерним роутерам через `UNHANDLED`.
  С `before_startup` до `before_shutdown` нельзя
  регистрировать хендлеры, фильтры и мидлвари или подключать роутеры.
- Алиасы `message`, `callback_query`, `edited_message` оставлены для переноса
  кода с aiogram. В новом коде и документации используй `message_created`,
  `message_callback`, `message_edited`.
- Флаги хендлеров определены в `maxo.routing.flags`. Объект `flags`
  импортируй из `maxo`.
- Для подписки webhook на используемые апдейты `collect_used_updates(dispatcher)`
  обходит дерево роутеров.
- В документации и примерах запускай long polling через `dp.run_polling(bot)`
  для нового цикла событий или `await dp.start_polling(bot)` внутри уже
  запущенного цикла. Оба метода `Dispatcher` принимают `backoff_config`.
- `LongPolling` подавляет `KeyboardInterrupt` в цикле обработки апдейтов.
  Остановкой управляет приложение. Перехват `SIGINT`/`SIGTERM` не добавляй
  без решения мейнтейнера.

### Bot API

- Описывай метод классом `MaxoMethod[Result]`, где `Result` - тип ответа после
  десериализации. Укажи `__url__`, `__method__` и маркеры полей из
  `maxo.bot.methods.markers` (`Path`, `Query`, `Header`, `Body`, `Form`, `File`)
  по контракту API.
- Привязывай методы к `Bot` через `unihttp.bind_method`. Экспортируй их
  из `maxo.bot.methods` и `maxo.methods`.
- `Dispatcher` вызывает `maxo.bot.warm_up()` при `BeforeStartup`.
  `bot/warming_up.py` находит подклассы `MaxoMethod` в `maxo.bot.methods`
  и готовит сериализаторы для методов, их результатов, `Updates` и
  `list[Attachments]`. Без диспетчера прогрев можно вызвать вручную.
- Новый метод с `format` или `disable_link_preview` добавляй в
  `METHODS_WITH_DEFAULTS` в `bot/defaults.py`. Перед отправкой
  `Bot.call_method` вызывает `apply_defaults`, который подставляет значения
  из `BotDefaults` только вместо `Omitted()`, включая поля
  `AnswerOnCallback.message`.
- Если MAX удалил метод или перестал его поддерживать, пометь класс
  декоратором `@deprecated(..., stacklevel=2)` из `typing_extensions`.
  Для сгенерированных методов задай пометку в `DEPRECATED_METHODS`.
  `bind_method` создаёт экземпляр при каждом вызове, поэтому
  `DeprecationWarning` укажет на строку пользователя с `bot.<метод>()`.
  mypy и IDE подсвечивают только импорт класса. В mypy включён код
  `deprecated`. На импортах устаревших символов внутри maxo и в тестах
  ставь `# type: ignore[deprecated]`.
- `await bot.me()` кеширует сведения о боте, `await bot.get_my_info()`
  обновляет кеш. Метод `bot.start()` устарел.
- По умолчанию при первом обращении к `bot.client` бот вызывает
  `maxo.bot.default_client()` и закрывает этот клиент в `Bot.close`.
  Переданный в `Bot(..., client=...)` клиент закрывай сам.
  Для своего клиента unihttp задай
  `base_url=maxo.bot.client.BASE_URL` и передай `get_retort()` в
  `request_dumper` и `response_loader`. Функция `maxo.bot.build_ssl_context()`
  добавляет корневой сертификат Минцифры.
- Мидлвари HTTP-клиента, заданные через `default_client(middleware=...)`,
  выполняются первыми. Затем идут мидлвари отдельного вызова,
  пользовательские мидлвари бота, `AuthMiddleware`, `UserAgentMiddleware`,
  `AttachmentNotReadyRetryMiddleware` и `NetworkErrorMiddleware`.
  `AuthMiddleware` добавляет `Authorization` только для URL без хоста.
- Ошибки API обрабатывают `MaxoMethod.on_error` и `validate_response` через
  `maxo.errors.api.raise_api_error`. При HTTP 200 с `"success": false` или
  непустым `error_code` стандартный `validate_response` выбрасывает
  `MaxBotBadRequestError`. У `AddMembers` этот метод пустой, чтобы вернуть
  частичный результат. Без отдельного теста и документации это не меняй.
- Заголовки `X-Max-Client-Name`, `X-Max-Client-Version`, `X-Max-Client-Runtime`
  повторяют телеметрию официальных Go- и TS-клиентов
  (max-messenger/max-bot-api-client-go#173,
  max-messenger/max-bot-api-client-ts#321), в документации MAX их нет.
  `UserAgentMiddleware` устанавливает их и `User-Agent` через
  `request.header.setdefault`.
- `upload_media` использует `bot.client`. Для `upload_media_resumable` и
  `download` бот открывает отдельные сессии aiohttp. `Bot.download`
  принимает URL или `AttachmentPayload` и пишет в файл либо возвращает
  `BinaryIO`.

### FSM и dialogs

- FSM включена в `Dispatcher` по умолчанию: `MemoryStorage`,
  `SimpleEventIsolation`, `DefaultKeyBuilder`. Для нескольких процессов - Redis
  storage/isolation.
- `DefaultKeyBuilder` по умолчанию строит из `StorageKey` строку
  `fsm:{chat_id}:{user_id}`. При `with_bot_id=True` добавляет `bot_id`,
  при `with_destiny=True` - `destiny`, в конце - `type_`, если он передан.
  Без `with_destiny=True` значение `destiny != "default"` даёт `ValueError`.
- Диалоги разделяют стеки по `destiny`. Для встроенного хранилища используй
  `Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))`. Если
  передаёшь готовое хранилище, настрой ключи в нём. `setup_dialogs` включает
  `with_destiny=True` только для своей стандартной изоляции событий.
- `setup_dialogs(dp)` вызывай после подключения диалогов к роутерам.
- `Dialog` наследует `Router`, но его `include()` выбрасывает `TypeError`.
  Свои апдейты диалог отбирает через `IntentFilter`.
- Для колбэков используй `intent_payload` и `remove_intent_id` из
  `dialogs/utils.py`. Они отделяют `intent_id` от данных виджета (`widget_id`
  или `widget_id:data`) символом `CB_SEP = "\x1d"`. По `intent_id` загружается
  контекст. ID виджета в окне и диалоге должны быть стабильны и уникальны.
- `manager.find(widget_id)` возвращает результат `widget.managed(manager)`
  или `None`, если в диалоге нет такого виджета.
- В `IntentErrorMiddleware`, если доступ к стеку разрешён, сначала сохрани
  контекст (если есть), затем стек и только потом сними блокировку. Иначе
  следующий апдейт может прочитать устаревшие данные. При отказе в доступе
  блокировка снимается сразу.
- В `bg().fg()` сохрани обработчик завершения задачи `_fail_entered`. Если
  событие не дойдёт до хендлера, без него ожидание `entered` не завершится.
- В стеке не больше 100 диалогов (`_STACK_LIMIT`). Для ограничения длины
  payload результат `new_int_id()` кодируется в короткую строку. В ID входят
  время в миллисекундах и случайное число. В одну миллисекунду ID двух
  диалогов могут совпасть. Устранение коллизий меняет публичный контракт.

## Публичный API

- Top-level `maxo` повторяет корень `aiogram`: `Bot`, `Dispatcher`, `Router`,
  `Ctx`, `BaseMiddleware`, `flags`, `html`, `md`, модули `enums`, `methods`,
  `types`, `__version__`. Не расширяй без причины, остальное импортируется из
  своих модулей.
- Апдейты MAX импортируй из `maxo.types`, обёртку `MaxoUpdate` и событие
  `ErrorEvent` - из `maxo.routing`. Сами обёртки бота не хранят.
  `ErrorEvent.event` возвращает исходное событие, `error` - исключение.
- Общие и API-исключения импортируй из `maxo.errors`, исключения диалогов -
  из `maxo.dialogs.api.exceptions`, управляющие исключения роутинга -
  из `maxo.routing.sentinels`.
- `maxo.methods` реэкспортирует `maxo.bot.methods`; `maxo.exceptions` и
  `maxo.filters` - постоянные алиасы `maxo.errors` и `maxo.routing.filters` для
  портирования с aiogram, без предупреждений и планов удаления (в отличие от
  переездов внутри пакета, которые кидают `DeprecationWarning`). Новый символ
  добавляй в `__all__` обоих модулей пары; расхождение ловит
  `tests/maxo/test_public_api.py`.
- Новый публичный символ - в ближайший `__init__.py` и его `__all__`.
- Задавай `__all__` кортежем. После последнего имени ставь запятую, даже
  если имя одно. Пустой кортеж записывай как `()`.
- В документации и примерах импортируй из публичных модулей. Пакет
  `maxo._internal` предназначен для внутреннего кода.

## Правила кода

- Без `from __future__ import annotations` в новых файлах.
- Инварианты, обходные решения и ограничения описывай в документации проекта.
  В коде оставляй только директивы для инструментов и docstring'и, которые
  используют Sphinx, CLI или генератор. В конце docstring точку не ставь.
  Сохраняй лицензии и сведения об авторстве заимствованного кода.
- Строки до 88 символов, двойные кавычки, отступ 4 пробела. Код должен
  проходить и `ruff format`, и `black` без изменений. Если форматтеры
  расходятся, перепиши новый код. Не меняй конфиги. Без отдельной задачи
  не переформатируй весь репозиторий.
- `mypy` `strict` для `src/maxo`, `tests`, `examples`; публичный код и тесты
  аннотированы полностью. В том же режиме `just mypy` проверяет `butcher`
  и `noxfile.py`.
- `Any`, `cast`, `type: ignore` и отключение lint-правил - только с локальным
  объяснением причины; у `type: ignore` - конкретный код ошибки. В `cast` тип
  передаётся объектом (`cast(Retort, x)`), строкой - только если импортирован под
  `TYPE_CHECKING`.
- Импорты на уровне модуля. При импорте - никаких сети, env, процессов, ФС и
  прочих side effects, кроме декларативной регистрации.
- Пути - `pathlib.Path`.
- Новые модели: `MaxoType` для API, `@dataclass(slots=True)` там, где в
  подсистеме принят dataclass.
- `just lint` гоняет ещё `codespell`, `slotscheck`, `bandit`: учитывай их в
  пользовательском тексте, `__slots__`, dataclass-моделях и security-коде.

## Кодогенерация

Перед правкой `butcher/`, сгенерированных файлов или свагеров прочитай
`butcher/AGENTS.md`. Скилл `.agents/skills/butcher-update` ссылается на тот
же порядок действий. При сверке с генератором используй справочник
`.agents/skills/butcher-update/references/manual-layer.md`.

Butcher генерирует часть файлов в `src/maxo/types`, `src/maxo/enums` и
`src/maxo/bot/methods` по двум версиям контракта MAX Bot API в
`max-swagger.json` и `max-swagger.yaml`. Меняй контракт, методы, типы,
перечисления, сериализацию, фасады, тесты и документацию согласованно.
Не правь сгенерированные файлы отдельно.

## Зависимости

- Runtime-зависимость - только по необходимости и с проверкой минимальной
  версии: CI тестирует и `lowest-direct`.
- Extras: `magic_filter`, `dishka`, `redis`, `fastapi`, `preview`. Новый extra -
  это `pyproject.toml`, docs, examples и тесты без внешнего сервиса.

## Тесты

- `pytest` с `asyncio_mode = auto`, моки из `unittest.mock` (`AsyncMock` для
  async). Тесты зеркалят подсистемы: `tests/maxo`, `tests/maxo_dialog`,
  `tests/maxo_webhook`.
- Проверяй поведение через публичный API. Для запросов бота оставляй цепочку
  мидлварей, подменяй только ответ внешнего сервиса. Моки также подходят
  для воспроизведения редких сбоев. Без реального MAX API и внешней сети.
- В каждой тестовой директории `__init__.py` (ruff `INP001`). Общие хелперы - в
  ближайший `conftest.py`, импорт `from .conftest import ...`.
- Готовые хелперы: `mock_manager` в `tests/maxo_dialog/widgets/conftest.py`,
  `create_text_message`/`create_photo_message`/`setup_mock_manager` в
  `tests/maxo_dialog/widgets/input/conftest.py`, `maxo.dialogs.test_tools`
  (`BotClient`, `MockMessageManager`, memory storage, локаторы клавиатуры),
  фикстуры `tests/maxo_webhook`. Фильтры виджетов читают `manager.event` -
  передай его в `setup_mock_manager`.
- Dialogs: проверяй края - пустой текст, сообщение без body, фильтр с `False`,
  `on_error`, `page=0` и `page > max`, пустой `ListGroup`.
- Hooks и transport сверяй с `tests/maxo_webhook`; секрет webhook тестируй в
  положительном и отрицательном сценарии.
- Для выборочного запуска используй `just test` для `tests/` или
  `just butcher-test` для `butcher/tests`. Обе команды принимают аргументы pytest
  и работают без порога покрытия.
- `just test-all` запускает nox из группы `tests`. Для Python 3.12, 3.13 и 3.14
  nox создаёт отдельные окружения с группами `tests`, `butcher` и всеми extras.
  В каждом сначала идут тесты из `tests/` с порогом покрытия `src/` в 90%,
  затем тесты из `butcher/tests`.
- `just all` один раз выполняет `just lint` с автоисправлениями и `just mypy`,
  затем запускает `just test-all`.

## Документация и примеры

- Новые страницы Sphinx пиши в формате reStructuredText в `docs/pages/`.
  Добавляй их в нужный `toctree` и `docs/_extra/llms.txt`. Проверь, что
  до страницы можно дойти из `docs/index.rst`.
- При сборке `docs/conf.py` обновляет `docs/pages/changelog.md` из GitHub
  Releases. До запуска сохрани локальную копию файла, после сборки проверь
  diff и восстанови исходное содержимое, если файл изменила только сборка.
  `docs/_build/` не коммить.
- Новая пользовательская возможность - обновить docs и, если уместно,
  `examples/`. README - короткие примеры, подробности - в `docs/pages/`.
- В примерах: явные observers (`message_created`, `message_callback`), алиасы -
  только как совместимость; клавиатуры - `maxo.utils.builders.KeyboardBuilder`;
  magic filter - `maxo.integrations.magic_filter.MagicFilter`; webhook -
  `SimpleEngine`, `AiohttpWebAdapter`/`FastApiWebAdapter`, `StaticRouting`,
  `Security`, `StaticSecretToken`, `collect_used_updates`.
- После правок `docs/conf.py`, `_static`, `_extra/llms.txt` или sitemap:
  `uv run sphinx-build -b html docs docs/_build/html`.

## CI

- В `lint.yml` и `test.yml` запускай одни и те же проверки на Linux, Windows
  и macOS. В `lint.yml` mypy проверяет типы на Python 3.12, 3.13 и 3.14.
  На Python 3.14 также запускаются `ruff check --no-fix`, `black --check`,
  `codespell src examples`, `slotscheck -m maxo`, `bandit -c pyproject.toml src
  -r`. Для шага slotscheck оставь `shell: bash`, чтобы команда с
  `PYTHONPATH=src` работала и на Windows.
- В `test.yml` на каждой ОС проверь все сочетания Python 3.12-3.14 с
  `lowest-direct` и `highest`. В каждом из 18 заданий запускай одну сессию
  nox, например `just test-all -s test-3.14 -- --cov-report=xml`.
  Аргументы после `--` получает только `pytest tests/`. Только на Linux
  сохраняй `coverage.xml` как артефакт и отправляй отчёт в Codecov.
- Задавай `UV_RESOLUTION` на уровне задания, чтобы и `uv run`, и `uv sync`
  в nox использовали один режим подбора зависимостей. Для локальной проверки
  минимальных версий запусти `UV_RESOLUTION=lowest-direct just test-all`.
- Python ставит `setup-uv` входом `python-version`, `actions/setup-python` нет.
  В `test.yml` разделяй кэш `uv` по ОС и режиму подбора зависимостей через
  `cache-suffix: ${{ matrix.os }}-${{ matrix.dependency-resolution }}`.
- `build.yml` собирает sdist и wheel, проверяет `twine check --strict` и
  `check_dist.py`; его же через `workflow_call` зовёт `publish.yml`, так что
  публикуется проверенный артефакт. `twine` закреплён в группе `dev` и зовётся
  через `uv run`, не `uvx`: версия проверяльщика не должна меняться сама.
- `check_dist.py` - единственный источник правды по содержимому дистрибутива
  (`py.typed`, `russiantrustedca.pem`, лицензии, отсутствие мусора,
  импортируемость из одного колеса). Его зовут CI и `just check-dist`; голая
  stdlib, запуск `uv run --no-project`. `twine check` этих отказов не ловит -
  скрипт не убирай.
- `publish.yml` публикует на PyPI по `release: published` через OIDC Trusted
  Publishing (environment `pypi`), сверяет версию артефакта с тегом и
  прикладывает дистрибутив к релизу. Токена PyPI в секретах нет и не должно быть.
  `workflow_dispatch` нет намеренно: он обходил бы сверку версии с тегом.
- `relator.yml` шлёт уведомления о новых issues и PR в Telegram.
- Сторонние actions закреплены по полному SHA с комментарием версии (`zizmor`,
  `unpinned-uses`); пины обновляет dependabot. Новый шаг - сразу с SHA,
  `actions/checkout` - с `persist-credentials: false`.
- Меняешь команды разработки - обновляй вместе `justfile`, `AGENTS.md` и
  workflows.

## Перед завершением задачи

- Чужие изменения не перезаписаны; локальные артефакты (`__pycache__`,
  `.DS_Store`, кэши линтеров, `coverage.xml`, `htmlcov/`, `docs/_build/`) не
  попали в коммит.
- Изменённое поведение покрыто тестами; публичный API, docs и examples
  синхронизированы.
- Релевантные проверки прогнаны; не запускавшиеся - с причиной.
- Коммиты - conventional commits (`feat:`, `fix:`, `docs:`, `chore:`), русский
  допустим, без `Co-Authored-By`. В PR-шаблоне честно отмечено использование
  ИИ: код может писать ИИ, но полностью проверяет его человек.
