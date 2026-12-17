# Ручной слой поверх генерации

Перечень собран сравнением чистой генерации с закоммиченным `src/maxo`
(`just butcher --output-dir <tmp>` + `diff -ru`). Всё перечисленное butcher
**стирает** при генерации поверх `src/maxo` - и не восстанавливает.

Держи список в актуальном состоянии: если ручной кусок переехал в
`butcher/overrides.py`, вычёркивай его отсюда.

## Файлы, которые butcher не пишет вообще

Лежат в тех же каталогах и от генерации не страдают, но про них легко забыть
при чистке:

- `src/maxo/types/base.py` - `MaxoType`, `BaseMaxoType`, `MaxUpdate`,
  `BaseUpdate`.
- `src/maxo/types/facades/base.py` - `BaseMethodsFacade`.
- `src/maxo/types/error_event.py`, `update_context.py`, `upload_media_result.py`,
  `clear_subscriptions_result.py`.
- `src/maxo/bot/methods/base.py`, `markers.py`.
- Методы вне свагера: `bots/edit_bot_info.py`, `chats/delete_chat.py`,
  `chats/get_chat_by_link.py`, `chats/get_chats.py`, `chats/set_admins.py`,
  `upload/upload_media.py`.
- `chats/delete_admin.py` - алиас `DeleteAdmin = DeleteAdmins`.

Их реэкспорт в сгенерированные `__init__.py` держат `TYPES_EXTRA_EXPORTS` и
`METHODS_EXTRA_EXPORTS` в `butcher/overrides.py`. `EditBotInfo`, `DeleteChat`,
`GetChats` и `GetChatByLink` помечены `@deprecated` прямо в файле, а в
`METHODS_EXTRA_EXPORTS` - флагом `deprecated=True`: их нет в документации
dev.max.ru, `GET /chats` там объявлен неподдерживаемым.

## `factory()` - фабричные конструкторы

Есть у: `AudioAttachment`, `ContactAttachment`, `FileAttachment`,
`InlineKeyboardAttachment`, `PhotoAttachment`, `ShareAttachment`,
`StickerAttachment`, `VideoAttachment` и у всех парных `*Request`:
`AudioAttachmentRequest`, `ContactAttachmentRequest`, `FileAttachmentRequest`,
`InlineKeyboardAttachmentRequest`, `PhotoAttachmentRequest`,
`ShareAttachmentRequest`, `StickerAttachmentRequest`, `VideoAttachmentRequest`.

На них завязаны `maxo/types/facades/attachments.py`,
`maxo/utils/builders/attachment_request.py`, `maxo/utils/hide_link.py` - без
`factory` падает уже `import maxo`.

## `to_request()` - вложение в форму запроса

- `Attachment` - `@abstractmethod to_request()` плюс импорт
  `AttachmentsRequests` под `TYPE_CHECKING`.
- Реализации: `AudioAttachment`, `ContactAttachment`, `FileAttachment`,
  `InlineKeyboardAttachment`, `LocationAttachment`, `PhotoAttachment`,
  `ShareAttachment`, `StickerAttachment`, `VideoAttachment`.

## Алиасы и хелперы «подражание aiogram»

| Тип                | Ручное                                                                                   |
|--------------------|-------------------------------------------------------------------------------------------|
| `Callback`         | `id`, `data`, `unsafe_data`                                                               |
| `CallbackButton`   | `callback_data`                                                                            |
| `Chat`             | `id`                                                                                       |
| `FileAttachmentPayload` | `id` (алиас `file_id`, как `MediaAttachmentPayload.id`)                               |
| `MarkupElement`    | `offset` (алиас `from_`) - на нём держатся `utils/formatting.py`, `utils/text_decorations.py` |
| `Message`          | `message` (нужен `MessageMethodsFacade`, без него класс абстрактный)                        |
| `ScheduledMessage` | `message` возвращает сам объект для `ScheduledMessageMethodsFacade` |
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
- `MessageCallback` - `# type: ignore[misc]` на классе. Импорты фасадов (`maxo.types.facades.callback`,
  `maxo.types.facades.message`) генерирует сам butcher по `FACADE_MODULES` в
  `overrides.py` - руками их поправлять больше не нужно.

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

## Хвосты методов

- `EditScheduledMessage._validate_content` отклоняет перенос без содержимого,
  чтобы сообщение не стало недоступным. Его вызывают `__post_init__`
  и `build_http_request` (импорты `HTTPRequest`, `RequestDumper`). Повторная
  проверка нужна, если после создания метода изменили текст или очистили вложения.
- `GetUpdates` - объявление класса с `slots=False` и метод `make_response`
  (терпимость к незагружаемым апдейтам).
- `UploadMedia.validate_response` - в ручном файле, генерацией не затирается.
- `AddMembers.validate_response` - пустой метод (с импортом
  `HTTPResponse`): MAX отвечает на этот метод частичным результатом при
  `success: false`, а `MaxoMethod.validate_response` иначе поднял бы ошибку.

## Докстринги, испорченные спекой

Исходный чанк содержит незакрытые или неправильные markdown-заборы в
описаниях: `editMyCommands`, `getAdmins` (два бэктика), `sendMessage` (четыре
бэктика), `getVideoAttachmentDetails`. Также сломаны curl-примеры
`getComments`, `sendComment` и `editComment`. В `max-swagger.json` они
исправлены, чтобы генерация сразу давала корректные docstring.

Параметр `disable_link_preview` у `sendComment` из официальной спеки убран, но
в `max-swagger.json` оставлен, чтобы не ломать публичный `SendComment`.

`notification` у `CallbackAnswer`, `stat` у `CommentMessage` и параметры
`before`/`after` у `GET /messages` есть только в `max-swagger.yaml`. В
`max-swagger.json` они дописаны с русскими описаниями: слияние двух публикаций
берёт описания из json, а типы и флаги - из yaml.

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

## Реестры и compat-слои, о которых легко не узнать

Генерация их не трогает, но по ним расходится ручная регистрация новых
апдейтов и фасадов. Полный порядок действий - в `butcher/AGENTS.md`.

- `src/maxo/serialization.py` - `TAG_PROVIDERS`, регистрация полиморфных типов
  в retort. Union-алиасы генерируются, а эта таблица - нет.
- `src/maxo/bot/warming_up.py` - кортеж методов `_METHOD_ROOTS`, полноту
  проверяет `tests/maxo/bot/test_warming_up.py`.
- `src/maxo/serialization.py` - `TypesWithFormat` и `TypesWithLinkPreview`,
  методы, которым подставляются `BotDefaults`.
- `src/maxo/types/facades/attachments.py` - `MEDIA_ATTACHMENT_FACTORIES`,
  карта `UploadType` -> `factory` для заливаемых медиа.
- `src/maxo/routing/middlewares/update_context.py` - ветки `isinstance`,
  которые заполняют `chat_id`/`user`/`user_id` в `UpdateContext`.
- `tests/maxo/types/facades/test_<name>.py` - по файлу на фасад, каждый со
  своими `parametrize`.
- `tests/maxo/types/test_accessors.py` - ручные списки полей для `unsafe_*`.

## Известный дрейф: генератор впереди дерева

Обратный случай - расхождение не в пользу `src/maxo`: генератор даёт более
точный тип, а в дереве лежит старый. Это **не поломка** и не твоя ошибка.

- `Chat.participants` - в спеке `additionalProperties: integer`, генератор даёт
  `dict[str, int]`, в дереве остался `dict[str, Any]`.

**Вердикт: в рамках обновления контракта такой дрейф не чинится.** Если файл не
попал в дельту двух генераций - не трогай его, даже если видишь расхождение.
Это отдельная задача и отдельный коммит: смена типа публичного поля ломает
пользовательский код и требует своего решения мейнтейнера. При сверке с
`.butcher/check` такие файлы обязаны остаться в списке расходящихся - это
норма.
