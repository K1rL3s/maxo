Updates
=======

Апдейты живут в :mod:`maxo.types`. Импорт из ``maxo.routing.updates``
удалён - используйте ``maxo.types``.

Неизвестные значения в событии
------------------------------

Если MAX пришлёт сообщение с текстом, фотографией и вложением нового типа,
обработчик получит текст и фотографию. Так работает стандартный загрузчик
из ``maxo.serialization.get_retort()``.

В сообщениях и комментариях maxo пропускает вложения, элементы разметки
и кнопки с неизвестным ``type``. Порядок остальных элементов сохраняется.
Если все кнопки в ряду неизвестны, maxo пропускает весь ряд.
В ``BotAdminPermissionsChanged.permissions`` остаются только права,
которые есть в ``ChatAdminPermission``.

Если maxo не распознает тип чата, видео или связанного сообщения,
загрузчик подставит одно из трёх значений ``UNKNOWN``.

.. list-table::
   :header-rows: 1

   * - Поле
     - Что получит обработчик
   * - ``Recipient.chat_type``
     - ``ChatType.UNKNOWN``
   * - ``VideoAttachment.video_type``
     - ``VideoType.UNKNOWN``
   * - ``LinkedMessage.type`` и ``CommentLinkedMessage.type``
     - ``MessageLinkType.UNKNOWN``

Перед вызовом ``answer_text()`` или ``reply_text()`` у ``MessageCreated``
проверьте ``update.message.recipient.chat_type``. При ``ChatType.UNKNOWN``
эти методы не могут выбрать получателя и завершаются с ``AssertionError``.

О каждом пропуске или замене maxo пишет предупреждение в журнал
``maxo.methods`` с первыми 64 символами значения. Из модели нельзя
восстановить пропущенные элементы и исходную строку. При сериализации
``UNKNOWN`` превращается в ``"unknown"``. Сама строка ``"unknown"``
уже входит в эти перечисления и не вызывает предупреждения.

Загрузчик пропускает или заменяет только незнакомые непустые строки
в перечисленных полях.
Неизвестный ``update_type``, отсутствие ``type`` у вложения или фотография
без ``payload`` по-прежнему приводят к ``LoadError`` при вызове
``get_retort().load()``.

Правила для кнопок и типа видео действуют только во вложениях входящих
сообщений и комментариев. При загрузке ``NewMessageBody`` неизвестная кнопка
вызовет ``LoadError``. Неизвестный тип вложения тоже вызовет ошибку при
загрузке ``list[Attachments]`` вне сообщения или ``AttachmentsRequests``.

Если при получении событий через ``GetUpdates`` возникнет ``LoadError``,
maxo проверит события по отдельности, пропустит ошибочные и сохранит
``marker``. В этом случае в журнал попадает всё содержимое пропущенного
события.

Типы событий
------------

.. autoclass:: maxo.types.BaseUpdate
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.MaxUpdate
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.MessageCreated
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.MessageCallback
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.MessageEdited
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.MessageRemoved
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.CommentCreated
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.CommentEdited
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.CommentRemoved
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.BotStarted
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.BotStopped
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.BotAddedToChat
   :members:
   :undoc-members:
   :show-inheritance:

С ноября 2026 года MAX присылает событие ``bot_added`` без поля ``user``.
Для старых событий поле доступно как ``Omittable[User]``. Если поле
отсутствует, контекст события содержит ``chat_id`` и тип чата, а ``user_id``
равен ``None``.

.. autoclass:: maxo.types.BotRemovedFromChat
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.BotAdminPermissionsChanged
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.UserAddedToChat
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.UserRemovedFromChat
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.ChatTitleChanged
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.DialogCleared
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.DialogMuted
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.DialogUnmuted
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.DialogRemoved
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.routing.events.ErrorEvent
   :members:
   :undoc-members:
   :show-inheritance:
