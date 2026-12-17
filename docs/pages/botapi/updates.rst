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

.. autoclass:: maxo.types.ErrorEvent
   :members:
   :undoc-members:
   :show-inheritance:
