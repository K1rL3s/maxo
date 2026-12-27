Updates
=======

Апдейты живут в :mod:`maxo.types`. Импорт из ``maxo.routing.updates``
удалён - используйте ``maxo.types``.

Неизвестные значения в событии
------------------------------

Если MAX пришлёт сообщение с текстом, фотографией и вложением нового типа,
обработчик получит текст и фотографию. В сообщениях и комментариях загрузчик
``maxo.serialization.get_retort()`` пропускает вложения, элементы разметки
и кнопки с неизвестным ``type``. Остальные элементы сохраняют порядок.
Ряд из одних неизвестных кнопок исчезает. Из списка прав
``BotAdminPermissionsChanged.permissions`` загрузчик убирает значения,
которых нет в ``ChatAdminPermission``.

Для неизвестных типов чата, видео и связанного сообщения загрузчик
подставляет ``UNKNOWN``.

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

Эти правила действуют только для незнакомых непустых строк в указанных
полях. О каждом пропуске или замене maxo пишет в журнал ``maxo.methods``
предупреждение с первыми 64 символами значения. Восстановить пропущенные
данные из модели нельзя. При сериализации ``UNKNOWN`` превращается в
``"unknown"``. При чтении этой строки предупреждения нет.

Неизвестный ``update_type``, вложение без ``type`` и фотография без ``payload``
по-прежнему вызывают ``LoadError`` при вызове ``get_retort().load()``.
Так же обрабатываются неизвестные кнопки в ``NewMessageBody`` и незнакомые
типы вложений в ``AttachmentsRequests`` и отдельном ``list[Attachments]``.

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
