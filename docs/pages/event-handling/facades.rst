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
сервером. Если MAX долго обрабатывает большой файл, увеличьте число
попыток, например ``UploadConfig(not_ready_max_retries=30)``.

При загрузке по частям бот читает файл с диска через ``FSInputFile``.
Держать весь файл в памяти не нужно. Сохраняются
:ref:`ограничения на размер файла <outbound-limits>`.

.. code-block:: python

    from pathlib import Path

    from maxo.types import MessageCreated
    from maxo.utils.upload_media import FSInputFile

    async def send_archive(update: MessageCreated, path: Path) -> None:
        await update.send_media(media=FSInputFile.file(path), text="Архив")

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

.. _outbound-limits:

Проверки перед отправкой
------------------------

При нарушении этих правил фасад выбросит ``ValueError`` до загрузки
файлов или отправки запроса в API. Эти проверки не действуют при прямом
вызове методов ``Bot`` и при разборе входящих событий.

- При отправке и редактировании сообщения или комментария фасад допускает
  до 4000 символов. Он считает длину строки через ``len`` вместе с разметкой.
  В ``callback_answer`` этот лимит относится к ``message.text``. Для уведомления
  ``notification`` и его алиаса ``text`` такой проверки нет.
- В сообщении может быть до 12 вложений, включая новые файлы и одну
  клавиатуру. Стикер или аудиозапись должны быть единственным вложением.
  К вложению типа ``file`` или ``contact`` можно добавить только клавиатуру.
- ``AttachmentRequestBuilder`` проверяет клавиатуру при добавлении и весь
  набор вложений при вызове ``build()``.

Клавиатура
~~~~~~~~~~

``KeyboardBuilder`` проверяет раскладку в конструкторе и при вызове ``build()``.
У пустого билдера ``build()`` возвращает ``[]``. Передать такую клавиатуру
во вложении нельзя. Чтобы удалить все вложения, включая клавиатуру,
передайте в ``edit_message`` параметр ``attachments=[]``.

На клавиатуре должно быть от 1 до 30 рядов и не больше 210 кнопок.
В одном ряду может быть до 7 кнопок. Если хотя бы одна из них имеет тип
``link``, ``open_app``, ``request_geo_location`` или ``request_contact``,
весь ряд ограничен 3 кнопками.

У каждой кнопки должен быть текст длиной от 1 до 128 символов.
Для ссылки допустимо до 2048 символов в ``url``, для кнопок ``callback``
и ``clipboard`` - до 1024 символов в ``payload``.

Метод ``add`` сам переносит кнопки на следующий ряд. Чтобы изменить
раскладку, вызовите ``adjust`` до ``build()``. Без аргументов ``adjust()``
вернёт автоматическую разбивку.

.. code-block:: python

    from maxo.utils.builders import KeyboardBuilder

    keyboard = KeyboardBuilder()
    for page in range(1, 5):
        keyboard.add_link(str(page), f"https://example.org/{page}")

    assert [len(row) for row in keyboard.build()] == [3, 1]
    assert [len(row) for row in keyboard.adjust(2).build()] == [2, 2]

Имя и размер файла
~~~~~~~~~~~~~~~~~~

Фасад проверяет имена и размеры всех новых файлов до первого запроса адреса
загрузки. В имени файла (``file_name``) допускается до 200 символов вместе
с расширением. Файл должен быть непустым. Верхняя граница для изображения -
50 МиБ, для видео - 250 МиБ, для аудио - 256 МиБ, для ``file`` - 4 ГиБ.
Загрузка по частям не меняет эти границы.

Сервер может отклонить файл и меньшего размера. Например, MAX может
иначе считать байты в мегабайте. Фасад не проверяет формат файла,
разрешение изображения или длительность записи.

Список доступных фасадов
------------------------

Ниже приведен список всех фасадов для различных типов событий. Все они
доступны из пакета: ``from maxo.types.facades import ChatMethodsFacade``.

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
