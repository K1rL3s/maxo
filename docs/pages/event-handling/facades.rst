Фасады
======

Фасад - это набор методов, подмешанных прямо в объект обновления (``MessageCreated``, ``MessageCallback`` и другие), которые упрощают взаимодействие с API и работу с контекстом события. Отдельного объекта для этого не требуется - методы вызываются на самом ``update``.

Зачем нужны фасады?
-------------------

Обычно, чтобы отправить сообщение в ответ пользователю, нужно знать ``chat_id`` или ``user_id`` и вручную вызывать методы бота. В классическом подходе это выглядит так:

.. code-block:: python

    await bot.send_message(chat_id=chat_id, text="Hello!")


С использованием фасада код становится короче и понятнее, так как ``update`` уже знает контекст текущего обновления (в каком чате произошло событие, кто его инициатор):

.. code-block:: python

    @router.message_created()
    async def echo(update: MessageCreated) -> None:
        await update.answer_text("Hello!")

Основные возможности
--------------------

- **Быстрые ответы**: методы ``answer_text``, ``reply_text``, ``send_media`` и другие автоматически подставляют нужные ID.
- **Управление клавиатурами**: методы для быстрой отправки или редактирования клавиатур.
- **Доступ к боту**: через свойство ``update.bot`` всегда доступен экземпляр бота.

Отправка медиа
--------------

Фасады поддерживают отправку медиа двумя способами:

- **Загрузка файла** - через ``InputFile`` (``BufferedInputFile``, ``FSInputFile``). Файл загружается на сервер автоматически.
- **По токену** - через ``MediaAttachmentsRequests`` (``PhotoAttachmentRequest``, ``VideoAttachmentRequest`` и т.д.). Используется, когда медиа уже загружено ранее и известен его токен.

Оба варианта можно передавать в параметр ``media`` методов ``send_message``, ``send_media`` и ``edit_message``. Тип ``MediaInput`` объединяет оба варианта:

.. code-block:: python

    from maxo.types.facades.attachments import MediaInput

Загрузка файла
~~~~~~~~~~~~~~

.. code-block:: python

    from maxo.utils.upload_media import BufferedInputFile

    photo = BufferedInputFile.image(content, "photo.jpg")
    await update.send_media(media=photo, text="Новое фото")

Все настройки загрузки собраны в ``maxo.bot.UploadConfig`` и передаются в
``Bot(upload_config=...)``. Способ выбирается полем ``method``
(``maxo.bot.UploadMethod``):

- ``AUTO`` (по умолчанию) - большие файлы грузятся resumable-протоколом
  (частями), мелкие - одним запросом. Порог - ``resumable_threshold``.
- ``RESUMABLE`` - всегда частями.
- ``SINGLE`` - всегда одним multipart-запросом.

В ``UploadConfig`` также задаются размер куска и ретраи resumable-загрузки,
ретраи отправки при ``attachment.not.ready`` и модель ожидания обработки файла
сервером. Для больших файлов повышайте ``not_ready_max_retries`` - сервер
обрабатывает многогигабайтные файлы дольше.

Resumable-загрузка читает файл по кускам и отправляет их последовательными
запросами. Для ``FSInputFile`` это значит, что большой файл стримится прямо с
диска и не держится в памяти целиком - так снимается лимит на размер (обычный
однозапросный аплоад падает на файлах около 2 ГБ). Для больших файлов
предпочитайте ``FSInputFile``:

.. code-block:: python

    from maxo import Bot
    from maxo.bot import UploadConfig, UploadMethod
    from maxo.utils.upload_media import FSInputFile

    # AUTO - значение по умолчанию; для очень больших файлов даём больше ретраев
    config = UploadConfig(method=UploadMethod.AUTO, not_ready_max_retries=30)
    bot = Bot(token, upload_config=config)

    video = FSInputFile.video("/path/to/large_video.mp4")
    await update.send_media(media=video, text="Большое видео")

Отправка по токену
~~~~~~~~~~~~~~~~~~

Если медиа уже было загружено или получено из входящего сообщения, можно использовать токен напрямую:

.. code-block:: python

    from maxo.types import PhotoAttachmentRequest

    photo = PhotoAttachmentRequest.factory(token=token)
    await update.send_media(media=photo, text="Фото по токену")

Комбинирование
~~~~~~~~~~~~~~

Можно смешивать оба типа в одном вызове - порядок вложений сохраняется:

.. code-block:: python

    from maxo.types import PhotoAttachmentRequest, VideoAttachmentRequest
    from maxo.utils.upload_media import BufferedInputFile

    media = [
        BufferedInputFile.image(new_photo_bytes, "photo.jpg"),
        VideoAttachmentRequest.factory(token=existing_video_token),
    ]
    await update.send_message(text="Микс медиа", media=media)

Комментарии к постам
--------------------

Методы ``Bot.send_comment``, ``Bot.edit_comment``, ``Bot.delete_comment``,
``Bot.get_comment_by_id`` и ``Bot.get_comments`` работают с комментариями к
постам каналов. Объект комментария имеет тип ``CommentMessage`` и поддерживает
как привычные методы ``send_message``, ``edit_message``, ``delete_message`` и
``get_message_by_id``, так и их явные алиасы с ``comment`` в названии.

.. code-block:: python

    from maxo.types import CommentCreated

    @router.comment_created()
    async def on_comment(update: CommentCreated) -> None:
        await update.reply_text("Ответ в той же ветке")

В комментариях не поддерживаются вложения, клавиатуры, ``notify=False`` и ссылки с типом ``forward``.
Фасад пишет warning и игнорирует такие параметры.
Если комментарии в канале отключены, MAX API может вернуть ``500 internal.error``.

Создание, изменение и удаление комментария приходят отдельными событиями
``comment_created``, ``comment_edited`` и ``comment_removed``. В первых двух
``update.message`` автоматически загружается как ``CommentMessage``, а методы
общего фасада вызывают API комментариев.

Отложенные сообщения
--------------------

Через ``Bot.send_scheduled_message`` можно запланировать отправку в диалог
по ``user_id`` или в чат либо канал по ``chat_id``. Комментарии отложить нельзя.
Передайте ``scheduled_at`` как ``datetime`` с часовым поясом. MAX принимает
дату в будущем в пределах 365 дней с момента создания сообщения.

.. code-block:: python

    from datetime import UTC, datetime, timedelta

    from maxo import Bot

    async def schedule(bot: Bot, chat_id: int) -> str:
        when = datetime.now(UTC) + timedelta(hours=1)
        text = "Встреча начнётся через 10 минут"
        result = await bot.send_scheduled_message(
            chat_id=chat_id,
            text=text,
            scheduled_at=when,
        )
        post = await result.message.edit_scheduled_message(
            scheduled_at=when + timedelta(minutes=15),
            text=text,
        )
        return post.unsafe_body.mid

При переносе передайте содержимое заново. Без текста, вложений и ссылки
maxo вызовет ``ValueError`` до отправки запроса. При изменении времени MAX меняет
``body.mid``. Для чтения, редактирования и удаления используйте ID из ответа.

Чтобы получить список, вызовите ``bot.get_scheduled_messages`` с ``chat_id``
или ``message_ids`` (до 50 ID). В списке ``messages`` может встретиться ``None``.
На событии ``get_scheduled_messages()`` подставляет ``chat_id``. Если в диалоге
его нет, метод вызовет ``AttributeIsEmptyError``. Тогда запросите сообщения
по известным ID через ``bot.get_scheduled_messages(message_ids=...)``.

maxo отправляет заголовок ``Idempotency-key``, только если передать
``idempotency_key`` в ``send_scheduled_message``. В `примере MAX
<https://dev.max.ru/docs-api/methods/POST/scheduled-messages/>`_ ключ имеет
формат UUID v4. При проверке в групповом чате два одинаковых запроса с одним
ключом создали два сообщения. После тайм-аута проверьте список по ``chat_id``,
если у бота есть права администратора. По одному ``user_id`` проверить результат
нельзя. В этом случае не повторяйте запрос автоматически.

На событии ``MessageCreated`` метод ``send_scheduled_message`` подставляет
``chat_id`` для группы или канала и ``user_id`` собеседника для диалога.
Он возвращает сразу ``ScheduledMessage``. На комментарии и событиях его
создания, изменения или удаления метод поднимает ``ValueError``.
Чтобы запланировать отдельный пост в канале, явно передайте ``chat_id``
в ``bot.send_scheduled_message``.

У ``ScheduledMessage`` и событий создания и изменения отложенного поста методы
``edit_scheduled_message``, ``delete_scheduled_message`` и
``get_scheduled_message_by_id`` берут ID из ``body.mid``. Если ``body`` отсутствует,
передайте известный ID через ``Bot``.

После публикации используйте новый ``message.body.mid`` из ``message_created``
и обычные методы сообщений. Прежний ID может прийти в ``message.scheduled_mid``.
Подробнее об ограничениях - в `документации MAX
<https://dev.max.ru/docs-api/use-cases/scheduled-messages/>`_.

Список доступных фасадов
------------------------

Ниже приведен список всех фасадов для различных типов событий. Пакет
``maxo.types.facades`` не переэкспортирует их напрямую (это привело бы к
циклическим импортам с типами апдейтов) - импортируйте из конкретного модуля.

.. automodule:: maxo.types.facades.base
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.bot
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.chat
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.message
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.scheduled_message
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.comment
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.callback
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.subscription
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.attachments
   :members:
   :undoc-members:
   :show-inheritance:
