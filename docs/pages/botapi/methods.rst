Methods
=======

.. warning::

   С 9 сентября 2026 года MAX ограничил
   `добавление участников в групповой чат
   <https://dev.max.ru/docs-api/methods/POST/chats/-chatId-/members/>`_.
   В maxo метод ``bot.add_members()`` помечен как устаревший. При HTTP 200
   он возвращает ``ModifyMembersResult`` даже при ``success=False``.
   В списке ``failed_user_ids`` указаны ID пользователей, которых не удалось
   добавить. Если MAX пропустил поле, в модели будет ``Omitted()``.
   Если MAX передал ``null``, в модели будет ``None``.

.. automodule:: maxo.bot.methods
   :members:
   :undoc-members:
