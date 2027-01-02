# AGENTS.md - butcher, кодогенерация maxo

Дополняет корневой `AGENTS.md`. Butcher генерирует модели в `src/maxo/types`,
перечисления в `src/maxo/enums` и методы в `src/maxo/bot/methods`.

## Две версии спецификации MAX Bot API

Обновляй обе версии контракта в корне проекта. Для генерации butcher
объединяет данные с сайта и из репозитория MAX.

- `max-swagger.json` - данные `dev.max.ru/docs-api`, которые загружает
  `examples/swagger_watcher.py`. Здесь есть русские описания, свежие методы и
  апдейты, права администратора и свёрнутые методы вроде `GET /chats`.
- `max-swagger.yaml` - схема из `max-messenger/api-schema`. Она дополняет
  данные сайта флагами `nullable`, `deprecated`, значениями
  `ChatStatus.suspended`, `mark_seen`, `view_stats` и параметрами `before`/`after`.

Скачай обе версии в `.butcher`, чтобы ошибка загрузки не затёрла файлы
в корне проекта.

```bash
mkdir -p .butcher
gh api repos/max-messenger/api-schema/contents/schema.yaml \
  -H "Accept: application/vnd.github.raw" > .butcher/schema.yaml

uv run python - <<'PY'
import asyncio, json, sys
from pathlib import Path

sys.path.insert(0, "examples")
from aiohttp import ClientSession, ClientTimeout
from swagger_watcher import REQUEST_HEADERS, fetch_openapi


async def main() -> None:
    async with ClientSession(
        headers=REQUEST_HEADERS,
        timeout=ClientTimeout(total=60),
    ) as session:
        spec = await fetch_openapi(session)
    Path(".butcher/site-swagger.json").write_text(
        json.dumps(spec, ensure_ascii=False, indent=4) + "\n",
    )


asyncio.run(main())
PY
```

После успешной загрузки замени `max-swagger.yaml` файлом
`.butcher/schema.yaml` целиком.
Сравни `.butcher/site-swagger.json` с `max-swagger.json` и перенеси только
изменения сайта. Сохрани ручные правки Markdown и примеров curl, свёрнутые
методы, оставленные для совместимости параметры и поля из YAML. Сверяйся с
`.agents/skills/butcher-update/references/manual-layer.md`.

В `merge.py` за основу взят JSON. Он задаёт описания и `required`. Из YAML
добавляются недостающие пути, методы, схемы, свойства, параметры, члены enum
и флаги `nullable`/`deprecated`. Части `allOf` сопоставляются по порядку,
только если их количество совпадает. Для поля или параметра, который есть
только в YAML, добавь в `max-swagger.json` его тип и русское описание.
Сверь тип с YAML. При совпадении ключей приоритет у JSON.

Для каналов MAX опускает `user` в `BotAddedToChatUpdate` с ноября 2026 года
и в `BotRemovedFromChatUpdate` с декабря. В YAML поле ещё обязательно.
В JSON оба поля необязательны. У `CommentRemovedUpdate` поле `user_id`
может отсутствовать или быть `null`, если комментарий оставлен от имени канала.

В декабре 2026 года на сайте нет встроенного JSON для `fetch_openapi`.
Сверяй страницы методов и объектов из `https://dev.max.ru/index.json`.
У методов в разделе «Результат» отдельные таблицы успеха и ошибки.
Поля `code` и `message` из «Ответ с ошибкой» относятся к `Error`.
Для отложенных сообщений см. раздел в `manual-layer.md`.

Поле `AudioAttachment.transcription` отсутствует
в описании сайта, но остаётся необязательным в YAML и в maxo.

MAX может опустить `User.username` или передать `null`. В обоих случаях
maxo возвращает `None` для совместимости с обработчиками.

## Запуск

```bash
just butcher --output-dir .butcher/gen
just butcher-test
```

`--spec` задаёт путь или URL основной спецификации, `--extra-spec` - второй
(по умолчанию `max-swagger.yaml`). Чтобы отключить слияние, передай
`--extra-spec=`. При записи `--extra-spec ""` команда `just butcher`
теряет пустой аргумент. Каталог `.butcher` включён в `.gitignore`.

**Для каждого снимка указывай новый пустой каталог в `--output-dir`.**
Генератор перезаписывает файлы целиком и оставляет файлы исчезнувших типов.
Без `--output-dir` он пишет в `src/maxo`. Такой запуск допустим только для
полной перегенерации после изменения самого butcher на чистом дереве.
Затем восстанови ручные правки по `manual-layer.md` и запусти все проверки.

## Устройство

Разбор свагера (`allOf`, `oneOf`/`anyOf`, `nullable` 3.0 и 3.1, форматы,
дефолты, `readOnly`, дискриминаторы, тела запросов, внешние `$ref`, коллизии
имён) делает PyPI-пакет `unihttp-openapi-generator` (dependency group
`butcher`), он строит IR. За butcher - только отличия maxo от свагера.

```text
max-swagger.json + max-swagger.yaml
  -> merge.merge_specs()      объединение публикаций
  -> spec.load()              build_ir генератора
  -> profile.build_profile()  maxo-трансформации IR в Model/Enum/Unions/Method
  -> render/*                 стиль вывода maxo
  -> emit.write()             запись + ruff конфигом проекта
```

`naming.py` - имена классов и пути модулей, `__main__.py` - CLI, `tests/` -
тесты профиля, рендера и слияния на маленькой фикстуре-спеке.

IR строится с двумя обязательными флагами (`spec.py`):

- `inheritance=True` - поля родителя остаются у родителя. Без него
  `PhotoAttachment` получил бы копию полей `Attachment`, а база стала бы
  union-алиасом.
- `omit_optionals=True` - необязательное поле - `Omittable[...] = Omitted()`, не
  `T | None = None`. Дефолты свагера у полей моделей и методов игнорируются.

`render/docs.py` разворачивает относительные ссылки, заменяет длинные тире
дефисом и неразрывные пробелы обычными. При генерации документации учти
остальные преобразования.

- `<br/>`, `<br>`, `</br>` превращаются в переносы строк.
- `collapse_list_blanks` убирает пустые строки перед пунктами списка в
  описаниях, включая методы. Блоки кода пропускает.
- `reflow_lists` сдвигает список на 4 пробела, если он идёт сразу после
  вводной строки. Это касается только типов и enum. В методах списки
  перемешаны с примерами curl.
- Поле без описания с типом-алиасом из `INLINE_ALIASES` берёт описание алиаса
  (`Subscribe.url` -> `SubscriptionUrl`).
- Параметр с `deprecated` получает абзац `_Устаревший параметр_`
  (`spec.mark_deprecated_parameters`): IR генератора флаг у параметров не
  переносит.
- `unsafe_*`-свойства идут по алфавиту имени поля.

## Оверрайды

Всё, чем maxo намеренно отличается от свагера, - данные в `overrides.py`;
логика - в `profile.py`, без зашитых имён схем. **Если после генерации файл
приходится одинаково править руками, правь таблицу, а не `src/maxo`.**

- `SKIP_SCHEMAS` / `SKIP_ENUMS` / `SKIP_OPERATIONS` - не генерировать. Пропуск
  базы каскадом уносит наследников.
- `REPLACED_BASES` - файл схемы не генерируется, подтипы остаются (`Update` ->
  ручной `MaxUpdate`), без каскада.
- `MODEL_BASE_OVERRIDES` - база, которой maxo уточняет плоскую схему
  (`CommentMessage` -> `Message`).
- `UNION_FILES` + `BASE_TO_UNION` - состав `attachments.py`, `buttons.py`,
  `markup_elements.py`, `updates.py` и замена ссылки на базу в аннотациях.
- `ENUM_EXTRAS` - самодельные члены enum и aiogram-алиасы
  (`AttachmentType.TEXT`, `ChatType.PRIVATE`, `ParseMode`, `ContentType`).
  Член, который есть хотя бы в одной публикации, сюда не пиши: будет дубль.
- `TYPE_ALIASES` - алиасы уровня модуля (`CallbackQuery = MessageCallback`).
- В `CLASS_MIXINS` укажи фасады модели. Импорты идут из `FACADES_MODULE`
  (`maxo.types.facades`), поэтому экспортируй новый фасад из этого пакета.
  Плоская схема с фасадами получает базу `FacadeMaxoType` из
  `FACADE_ROOT_BASE_CLASS`. Явная база из `MODEL_BASE_OVERRIDES` или родитель
  из схемы имеют приоритет.
- `TYPES_EXTRA_EXPORTS` / `METHODS_EXTRA_EXPORTS` - ручные символы в
  сгенерированных `__init__.py`.
- `INLINE_ALIASES`, `TIMESTAMP_HINTS` - скаляры, встраиваемые как тип, и слова,
  по которым int64 считается таймстемпом.
- `METHOD_FIELD_TYPES` - тип поля метода по `(класс, поле)`, где свагер описан
  неверно и генератор выводит `Any` (`GetMessages.message_ids` - массив без
  `items`).
- `METHOD_FIELD_DESCRIPTIONS` - описание поля метода, когда одна wire-модель
  служит операциям с разной семантикой.
- `MODEL_FIELD_OVERRIDES` (`FieldOverride`) задаёт для пары `(класс, поле)`
  тип, признак `omittable` и при необходимости директиву `type: ignore`.
  Для ссылки на другую схему используй `ref=...`, чтобы сохранить `nullable`
  поля. Параметр `annotation` заменяет тип целиком.
- `DEPRECATED_METHODS` - сгенерированный метод, который MAX убрал, и текст
  предупреждения: класс получает `@deprecated(..., stacklevel=2)`. Сайт
  сообщает об удалении только прозой и вендорским полем `disable-notification`,
  флага `deprecated` у операций нет ни в одной публикации. Ручной устаревший
  метод помечается `ExtraExport(..., deprecated=True)`. Импорт устаревших
  методов в `maxo/bot/methods/__init__.py` butcher пишет с
  `# type: ignore[deprecated]`.

## Ручной слой

При генерации поверх `src/maxo` теряются ручные правки в сгенерированных
файлах, включая `factory()`, `to_request()`, свойства и сужения типов.
Без алиасов-свойств падает `just mypy`, без фабрик медиа - уже `import maxo`.
Отдельные ручные файлы остаются на диске. Оба списка и их зависимости держи
в `.agents/skills/butcher-update/references/manual-layer.md`.

## Обновление контракта

Переноси только разницу между результатами генерации по старым и новым
спецификациям.

1. Убедись, что команда
   `git status --porcelain -- src/maxo/types src/maxo/enums src/maxo/bot/methods`
   ничего не выводит.
2. Обнови оба файла по разделу «Две версии спецификации MAX Bot API».
   Сохрани локальные правки спецификаций, если они есть.
3. Если каталоги `before`, `after` или `check` в `.butcher` уже существуют,
   выбери новые имена и подставь их во все команды ниже.
   Снимок по старым спецификациям сделай до правок `overrides.py`.
   Иначе изменения существующего класса попадут в оба снимка и исчезнут
   из сравнения.

   ```bash
   mkdir -p .butcher
   git show HEAD:max-swagger.json > .butcher/spec-before.json
   git show HEAD:max-swagger.yaml > .butcher/spec-before.yaml
   just butcher --spec .butcher/spec-before.json \
     --extra-spec .butcher/spec-before.yaml --output-dir .butcher/before
   ```

   Запиши расхождения с `src/maxo` по командам `diff -rq` ниже,
   подставив `before` вместо `check`.
   Обнови оверрайды (`CLASS_MIXINS` для нового апдейта,
   `MODEL_BASE_OVERRIDES` для новой базы) и сделай второй снимок.

   ```bash
   just butcher --output-dir .butcher/after
   diff -ru .butcher/before .butcher/after
   ```

   Если после создания `after` добавил оверрайд, сделай новый снимок с ним
   в пустом каталоге и заново перенеси изменения затронутого типа.
4. Перенеси дельту в `src/maxo`: новый файл - целиком, изменённый - по ханкам
   (`patch -p2 -d src/maxo` по `diff -ru` работает, проверь `.orig`/`.rej`),
   исчезнувший - удали, проверив символ в `src/`, `tests/`, `docs/`,
   `examples/`, `butcher/`.
5. Сверь дерево с новым снимком:

   ```bash
   just butcher --output-dir .butcher/check
   diff -rq src/maxo/types .butcher/check/types
   diff -rq src/maxo/enums .butcher/check/enums
   diff -rq src/maxo/bot/methods .butcher/check/bot/methods
   ```

   Сравни расхождения, включая `Only in`, с теми, что были до обновления.
   Новые расхождения допустимы только для запланированных ручных правок.
   Если генератор указывает более точный тип, как для `Chat.participants`,
   сохрани прежнее расхождение.
6. `just butcher-test` (если менялся `butcher/`), `just lint`, `just mypy`,
   `just test`, `PYTHONPATH=src uv run python -c "import maxo"` (ловит циклы
   импортов).

При генерации в отдельный каталог Ruff может отнести ещё не существующий
в `src/maxo` тип к сторонним зависимостям. isort распознаёт локальный
модуль, только если он есть на диске (`src = ["src", "examples", "tests"]`).
После переноса проверь блоки импортов и запусти `uv run ruff check --fix`
на затронутых файлах.

## Новый тип апдейта

Помимо модели, экспортов и union `Updates`, которые создаст butcher,
проверь ручные регистрации и документацию.

- Подбери фасады в `overrides.CLASS_MIXINS` по полям апдейта.
  Для `chat_id` нужен `ChatMethodsFacade`, для сообщения -
  `MessageMethodsFacade`. У `MessageCallback` сначала идёт
  `CallbackMethodsFacade`, затем `MessageMethodsFacade`. У `CommentCreated`
  и `CommentEdited` - `CommentMethodsFacade`.
- `serialization.py` - запись в `_UPDATE_TAGS` (см. таблицу ниже).
- `routing/routers/simple.py` - `UpdateObserver[X]()` и запись в `_observers`.
- В `routing/middlewares/update_context.py` добавь ветку `isinstance`
  для доступных в апдейте `chat_id`, `user`, `user_id` и типа чата.
  От них зависят ключи FSM, диалоги и фильтры.
- `docs/pages/botapi/updates.rst` (`autoclass`),
  `docs/pages/event-handling/routers.rst` (таблица событий),
  `examples/all_updates.py`.
- `tests/maxo/routing/test_updates_registration.py` проверяет наличие
  observer'а и уникальность типа для каждого члена `Updates`. Проверь также
  на входном событии, что хендлер получает нужный `UpdateContext`.

## Новый полиморфный подтип

Butcher собирает union из `discriminator.mapping`. Для сериализации добавь
в `src/maxo/serialization.py` пару «класс - значение enum», например
`MessageCreated: UpdateType.MESSAGE_CREATED`. Из этих таблиц через
`_TAG_GROUPS` собирается `TAG_PROVIDERS`. Проверь загрузку из JSON в union
и обратное преобразование с тем же тегом.

| База                | Таблица                    | Поле JSON       | Enum                    |
|---------------------|----------------------------|-----------------|-------------------------|
| `Update`            | `_UPDATE_TAGS`              | `update_type`   | `UpdateType`            |
| `Attachment`        | `_ATTACHMENT_TAGS`          | `type`          | `AttachmentType`        |
| `AttachmentRequest` | `_ATTACHMENT_REQUEST_TAGS`  | `type`          | `AttachmentRequestType` |
| `MarkupElement`     | `_MARKUP_TAGS`              | `type`          | `MarkupElementType`     |
| `Button`            | `_BUTTON_TAGS`              | `type`          | `ButtonType`            |

Имя поля JSON бери из `discriminator.propertyName` базовой схемы.
У апдейтов это `update_type`, а в классе поле называется `type`
(`ClassVar` в `MaxUpdate`).

Для входящего вложения реализуй `to_request()`, который возвращает парный
`*Request`. Сверь `factory()` у обоих типов с аналогичными вложениями.
Например, у геолокации фабрики нет. Проверь свойство для нового вложения
в `MessageBody` и ветку в `attachment_type`. Для загрузки через `UploadType`
добавь имя класса вложения в `_MEDIA` в `butcher/overrides.py`, а фабрику
запроса - в `MEDIA_ATTACHMENT_FACTORIES` в `types/facades/attachments.py`.
Из `_MEDIA` butcher строит `MediaAttachments` и `MediaAttachmentsRequests`.

## Разработка butcher

- Ошибку генератора исправляй в upstream, не костылём в butcher; подъём
  закреплённой версии - отдельным изменением.
- `just mypy` и Ruff проверяют генератор вместе с его тестами.
- Тесты butcher вне автосбора `pytest` (`testpaths = ["tests"]`), запуск -
  `just butcher-test`. Трансформация профиля закрывается тестом в
  `tests/test_profile.py`, форма вывода - в `tests/test_render.py`. Фикстура в
  `tests/conftest.py` намеренно урезана: профиль переживает спеку без части
  схем из таблиц оверрайдов.
