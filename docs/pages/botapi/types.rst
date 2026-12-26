Types
=====

События MAX, их поля и методы описаны в разделе :doc:`updates`.

В ответах ``SimpleQueryResult`` и ``ModifyMembersResult`` поле ``code``
содержит код ошибки. Оно может отсутствовать или быть ``None``.
Свойство ``unsafe_code`` возвращает строку и вызывает
``AttributeIsEmptyError``, если код отсутствует или равен ``None``.

.. automodule:: maxo.types
   :members:
   :exclude-members: +BaseUpdate, MaxUpdate, MessageCreated, MessageCallback,
                     MessageEdited, MessageRemoved, CommentCreated, CommentEdited,
                     CommentRemoved, BotStarted, BotStopped, BotAddedToChat,
                     BotRemovedFromChat, BotAdminPermissionsChanged, UserAddedToChat,
                     UserRemovedFromChat, ChatTitleChanged, DialogCleared,
                     DialogMuted, DialogUnmuted, DialogRemoved
   :undoc-members:
   :show-inheritance:
