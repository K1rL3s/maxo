Updates
=======

Апдейты живут в :mod:`maxo.types`. Импорт из ``maxo.routing.updates``
удалён - используйте ``maxo.types``.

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

MAX пока присылает события об отложенных сообщениях только для постов
в каналах. Время отправки в ``update.message.scheduled_at`` может отсутствовать.
При публикации приходит обычное событие ``message_created``. Поле
``update.message.scheduled_mid`` связывает опубликованный пост с отложенным.

.. autoclass:: maxo.types.ScheduledMessageCreated
   :no-index:
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.ScheduledMessageEdited
   :no-index:
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.ScheduledMessageRemoved
   :no-index:
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.ScheduledMessageFailed
   :no-index:
   :members:
   :undoc-members:
   :show-inheritance:

В ``ScheduledMessageFailed`` код ``reason=1`` означает, что MAX исчерпал
попытки отправки. Причина может быть ``None``.

.. autoclass:: maxo.types.CommentCreated
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.CommentEdited
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: maxo.types.CommentRemoved
   :no-index:
   :members:
   :undoc-members:
   :show-inheritance:

Если комментарий написан от имени канала, ``CommentRemoved.user_id`` может
отсутствовать или быть ``None``. Проверяйте его через ``maxo.omit.is_defined``.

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

.. autoclass:: maxo.types.BotRemovedFromChat
   :no-index:
   :members:
   :undoc-members:
   :show-inheritance:

Для каналов MAX пропускает поле ``user`` в ``bot_added`` и ``bot_removed``.
В групповых чатах оно может прийти. Оба события используют ``Omittable[User]``.
Если поле отсутствует, контекст сохраняет ``chat_id`` и тип чата, а ``user_id``
равен ``None``.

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
