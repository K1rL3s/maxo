Types
=====

События MAX, их поля и методы описаны в разделе :doc:`updates`.

В ответах ``SimpleQueryResult`` и ``ModifyMembersResult`` поле ``code``
содержит код ошибки. Оно может отсутствовать или быть ``None``.
Свойство ``unsafe_code`` возвращает строку и вызывает
``AttributeIsEmptyError``, если код отсутствует или равен ``None``.

Сравнение и хеширование
-----------------------

По умолчанию две модели на основе ``MaxoType`` равны, если у них один и тот же
тип и совпадают значения полей. При сравнении сообщений и событий оператор
``==`` пропускает поле ``_bot`` (``compare=False``), поэтому привязка к боту
не влияет на равенство.

Модели изменяемы и не хешируются. Попытка добавить модель в ``set`` или
использовать её как ключ ``dict`` вызовет ``TypeError``. В словаре пользователей
ключом может служить ``user.user_id``, а в словаре сообщений с телом -
``message.body.mid``.

Чтобы учесть каждого пользователя один раз, соберите ID в множество.
В примере пользователь сменил имя, а его ID остался прежним.

.. code-block:: python

    from maxo.types import User

    before = User(first_name="Иван", is_bot=False, user_id=42)
    after = User(first_name="Ваня", is_bot=False, user_id=42)

    assert before != after
    assert {user.user_id for user in (before, after)} == {42}

API
---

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
