# Ручной слой поверх генерации

Выполни `just butcher --output-dir <tmp>`, где `<tmp>` - пустой каталог.
Сравни результат с `src/maxo` через `diff -ru`. При генерации поверх дерева
butcher целиком перезаписывает сгенерированные файлы. Ручные правки в них
теряются, а отдельные файлы из списка ниже остаются на месте.

Если перенёс ручную правку в `butcher/overrides.py`, убери её из списка
расхождений.

## Файлы, которые butcher не создаёт

- `src/maxo/types/base.py` - `MaxoType`, `FacadeMaxoType`, `BaseUpdate`,
  `MaxUpdate`.
- `src/maxo/types/binding.py` - `bind_bot`.
- Весь пакет `src/maxo/types/facades/`, включая `BotMethodsFacade` в `bot.py`.
- `src/maxo/types/upload_media_result.py`, `clear_subscriptions_result.py`.
- `src/maxo/bot/methods/base.py`, `markers.py`.
- Ручные методы - `bots/edit_bot_info.py`, `chats/delete_chat.py`,
  `chats/get_chat_by_link.py`, `chats/get_chats.py`, `chats/set_admins.py`,
  `upload/upload_media.py`.
- `chats/delete_admin.py` - алиас `DeleteAdmin = DeleteAdmins`.

Экспорт ручных типов, `bind_bot` и методов из сгенерированных `__init__.py`
задают `TYPES_EXTRA_EXPORTS` и `METHODS_EXTRA_EXPORTS` в `butcher/overrides.py`.
Фасады экспортируй из `maxo.types.facades`. Для `EditBotInfo`, `DeleteChat`,
`GetChats` и `GetChatByLink` сохрани и декоратор `@deprecated` на классе,
и флаг `deprecated=True` в `METHODS_EXTRA_EXPORTS`. На dev.max.ru метод
`GET /chats` помечен как неподдерживаемый, остальные отсутствуют.

## `factory()` - фабричные конструкторы

Фабрики есть у `AudioAttachment`, `ContactAttachment`, `FileAttachment`,
`InlineKeyboardAttachment`, `PhotoAttachment`, `ShareAttachment`,
`StickerAttachment`, `VideoAttachment` и у всех парных `*Request`:
`AudioAttachmentRequest`, `ContactAttachmentRequest`, `FileAttachmentRequest`,
`InlineKeyboardAttachmentRequest`, `PhotoAttachmentRequest`,
`ShareAttachmentRequest`, `StickerAttachmentRequest`, `VideoAttachmentRequest`.

Фабрики вызываются в `maxo/types/facades/attachments.py`,
`maxo/utils/builders/attachment_request.py` и `maxo/utils/hide_link.py`.
При `import maxo` таблица `MEDIA_ATTACHMENT_FACTORIES` обращается к
фабрикам файлов, аудио и видео. Без них импорт завершится ошибкой.

## `to_request()` - вложение в форму запроса

- `Attachment` - `@abstractmethod to_request()` плюс импорт
  `AttachmentsRequests` под `TYPE_CHECKING`.
- Реализации: `AudioAttachment`, `ContactAttachment`, `FileAttachment`,
  `InlineKeyboardAttachment`, `LocationAttachment`, `PhotoAttachment`,
  `ShareAttachment`, `StickerAttachment`, `VideoAttachment`.

## Алиасы и свойства для совместимости с aiogram

| Тип                | Ручное                                                                                   |
|--------------------|-------------------------------------------------------------------------------------------|
| `Callback`         | `id`, `data`, `unsafe_data`                                                               |
| `CallbackButton`   | `callback_data`                                                                            |
| `Chat`             | `id`                                                                                       |
| `FileAttachmentPayload` | `id` (алиас `file_id`, как `MediaAttachmentPayload.id`)                               |
| `MarkupElement`    | `offset` (алиас `from_`) - на нём держатся `utils/formatting.py`, `utils/text_decorations.py` |
| `Message`          | `message` возвращает `self` для `MessageMethodsFacade`                                        |
| `ScheduledMessage` | `message` возвращает `self` для `ScheduledMessageMethodsFacade` |
| `MessageBody`      | `id`, `keyboard`, `reply_markup`, `photo`, `video`, `audio`, `file`, `sticker`, `contact`, `share`, `location`, `_unparse_entities`, `html_text`, `md_text`, `attachment_type`, `content_type` |
| `MessageCallback`  | `callback_id`, `id`, `payload`, `data`, `user`, `from_user`                                |
| `MessageCreated`   | `text`, `user_id`                                                                          |
| `MessageEdited`    | `text`                                                                                     |
| `User`             | `id`, `fullname`, `full_name`                                                              |

## Ссылки на сообщения

`generated_url` и `unsafe_generated_url` у `Message` и `LinkedMessage` вместе с
импортом `from maxo.utils.link import id_to_message_url`.

## Поля и сужения, которых нет в спеке

- `Chat.chat_message_id: Omittable[str | None]` + `unsafe_chat_message_id`.
- `ShareAttachment.payload` - `field(default_factory=ShareAttachmentPayload)`
  вместо обязательного поля.
- `MessageCallback` - `# type: ignore[misc]` на классе и импорт `User` для
  свойства `user`. Импорт `CallbackMethodsFacade` и `MessageMethodsFacade`
  из `maxo.types.facades` генерирует butcher по `CLASS_MIXINS` и
  `FACADES_MODULE` в `overrides.py`.

`MessageButton.text` и `PhotoAttachmentRequestPayload.photos` руками уже **не**
правятся - они генерируются через `MODEL_FIELD_OVERRIDES`.

`CommentCreated.message` и `CommentEdited.message` сужаются с ошибочного
`Message` в Swagger до `CommentMessage` через `FieldOverride(ref=...)`.
`CommentMessage` наследует `Message` и `CommentMethodsFacade`, который сам
наследует `MessageMethodsFacade`: поэтому общий API сообщения сохраняется, а
`answer()` использует методы комментариев.

`OpenAppButton.web_app` в json необязателен, а yaml поле требует: без него
API отвечает 400 `Field 'webApp' cannot be null`. Тип оставлен
сгенерированным, `Omittable[str]`, иначе входящее сообщение с кнопкой без
`web_app` не загружается. Обязательность держит запрос:
`KeyboardBuilder.add_open_app(..., *, web_app)` и виджет `WebApp`.

`VideoAttachmentDetails.thumbnail` в Swagger ссылается на
`PhotoAttachmentPayload` с обязательными `photo_id` и `token`, а
`GET /videos/{videoToken}` присылает только `{"url": ...}`, и ответ не
загружается. Поэтому `FieldOverride(ref="VideoThumbnail")` - тот же тип, что у
`VideoAttachment.thumbnail`.

## Отложенные сообщения

В [Update](https://dev.max.ru/docs-api/objects/Update/) время `scheduled_at`
необязательно для `scheduled_message_created` и `scheduled_message_edited`.
В ответах методов оно обязательно. Поэтому у общей модели `ScheduledMessage`
поле помечено как `omittable` в `MODEL_FIELD_OVERRIDES`. Для POST и PUT
`NewScheduledMessageBody` добавляет к `NewMessageBody` обязательное время.

В [примере POST](https://dev.max.ru/docs-api/methods/POST/scheduled-messages/)
есть заголовок `Idempotency-key`. В групповом чате 17.12.2026 MAX принял
запрос и без него. Сохрани необязательный `Header` и `name_mapping`
в `serialization.py`, чтобы передавать имя с дефисом.

В том же чате PUT с `null` в `text`, `attachments` и `link` вернул HTTP 200
с кодом `empty.response.body`. В списке вместо сообщения пришёл `null`.
Поэтому `MaxoMethod.validate_response` распознаёт этот код ошибки,
а `ScheduledMessageList.messages` допускает элементы `None`.

## Ручные изменения методов

- `EditScheduledMessage._validate_content` отклоняет перенос без содержимого,
  чтобы сообщение не стало недоступным. Его вызывают `__post_init__`
  и `build_http_request` (импорты `HTTPRequest`, `RequestDumper`). Повторная
  проверка нужна, если после создания метода изменили текст или очистили вложения.
- У `GetUpdates` сохрани `slots=False` и метод `make_response`. При
  `LoadError` он разбирает апдейты по одному, пропускает повреждённые
  и сохраняет `marker`.
- `UploadMedia.validate_response` - в ручном файле, генерацией не затирается.
- Сохрани пустой метод `AddMembers.validate_response` и импорт `HTTPResponse`.
  Так устаревший `AddMembers` возвращает частичный результат при
  `success: false`, а `MaxoMethod.validate_response` выбросил бы исключение.

## Ручные правки в `max-swagger.json`

На сайте в описаниях `editMyCommands` и `getVideoAttachmentDetails`
нарушена разметка блоков кода. У `getAdmins` стоят две обратные кавычки,
у `sendMessage` - четыре. В `max-swagger.json` исправлены эти блоки
и примеры curl для `getComments`, `sendComment`, `editComment` и `editMessage`.
В примере `editMessage` на сайте в конце тела запроса стоит лишняя `}`.
Сохрани исправления при обновлении, иначе ошибки попадут в docstring.

Параметр `disable_link_preview` у `sendComment` из официальной спеки убран, но
в `max-swagger.json` оставлен, чтобы не ломать публичный `SendComment`.

`notification` у `CallbackAnswer`, `stat` у `CommentMessage` и параметры
`before`/`after` у `GET /messages` есть только в `max-swagger.yaml`. В
`max-swagger.json` они дописаны с русскими описаниями: слияние двух публикаций
сохраняет описания и типы из JSON, а недостающие флаги берёт из YAML.

У `NewMessageBody.text` на сайте нет описания: оно дописано в
`max-swagger.json`. Смысл `null` и пустой строки при редактировании задаёт
`METHOD_FIELD_DESCRIPTIONS` для `EditMessage.text`.

`avatar_url` и `full_avatar_url` по обеим спекам есть только у
`UserWithPhoto`, но пользователь в апдейтах (`bot_started` и других) приходит
с ними. В `max-swagger.json` они дописаны и в `User`, иначе adaptix молча
отбрасывает аватар.

`VideoAttachment.video_type` и enum `VideoType` (`video`, `video_message`) нет
ни в одной публикации, но MAX присылает поле во входящих видео: его добавил
официальный Go-клиент (max-messenger/max-bot-api-client-go#172). Поле и схема
`VideoType` дописаны в `max-swagger.json`, поле - `nullable`, как соседние
поля видео.

`MediaAttachmentPayload.id` нет ни в одной публикации, но MAX присылает его в
payload входящих и отправленных видео и аудио, одинаковый для одного медиафайла
в разных сообщениях. Поле дописано в `max-swagger.json` необязательным и
`nullable`. У файла вместо него приходит `fileId` в camelCase: в
`max-swagger.json` у `FileAttachmentPayload` дописано свойство `fileId`, butcher
генерирует из него `file_id`, а wire-имя задаёт
`name_mapping(FileAttachmentPayload, map={"file_id": "fileId"})` в
`serialization.py`, как у `UploadMediaResult`.

## Ручные регистрации и тесты

При добавлении метода, апдейта или фасада проверь связанные модули.
Порядок обновления контракта описан в `butcher/AGENTS.md`.

- `src/maxo/serialization.py` - таблицы тегов для `_TAG_GROUPS`, из которых
  собирается `TAG_PROVIDERS`. Список таблиц есть в `butcher/AGENTS.md`.
- `src/maxo/bot/warming_up.py` находит методы по экспортам `maxo.bot.methods`.
  При добавлении метода проверь привязку на `Bot` и реэкспорт из `maxo.methods`.
  Прогрев проверяют `tests/maxo/test_binding.py` и
  `tests/maxo/routing/test_dispatcher_warm_up.py`.
- `src/maxo/bot/defaults.py` - `METHODS_WITH_DEFAULTS` для подстановки
  `BotDefaults`. Список проверяет
  `tests/maxo/test_serialization.py::test_types_with_defaults_match_declared_fields`.
- `src/maxo/types/facades/attachments.py` - `MEDIA_ATTACHMENT_FACTORIES`,
  соответствие между `UploadType` и `factory` для загрузки медиа.
- `src/maxo/routing/events.py` - `MaxoUpdate` и `ErrorEvent`. Оба типа
  экспортируются из `maxo.routing`.
- `src/maxo/routing/middlewares/update_context.py` - ветки `isinstance`,
  которые заполняют `chat_id`/`user`/`user_id` в `UpdateContext`.
- `tests/maxo/types/facades/` - тесты фасадов чата, комментариев, сообщений
  и подписок. Колбэки и вложения проверяют
  `tests/maxo/types/test_message_callback.py` и
  `tests/maxo/utils/test_attachments_facade.py`.
- `tests/maxo/types/test_accessors.py` - проверки свойств `unsafe_*`.

## Известное расхождение в `Chat.participants`

В спецификации указано `additionalProperties: integer`. Генератор выводит
`dict[str, int]`, а в `src/maxo` остаётся `dict[str, Any]`. Сохрани это
расхождение при сверке с `.butcher/check`.

При обновлении контракта не правь файлы, которые не попали в разницу
двух снимков. Изменение типа публичного поля может нарушить совместимость
с пользовательским кодом. Для него нужны отдельное решение мейнтейнера,
задача и коммит.
