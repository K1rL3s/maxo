Methods
=======

Для вызова метода используйте ``await bot.send_message(...)`` или передайте
экземпляр метода из ``maxo.methods`` в ``await bot.call_method(...)``.
См. :doc:`bot` и :doc:`omitted`.

.. warning::

   ``DeleteChat``, ``GetChatByLink``, ``GetChats`` и ``EditBotInfo``
   оставлены для совместимости. MAX больше не поддерживает эти вызовы.
   Для установки команд используйте ``EditMyCommands`` (``bot.edit_my_commands``).

   С 9 сентября 2026 года MAX ограничил
   `добавление участников в групповой чат
   <https://dev.max.ru/docs-api/methods/POST/chats/-chatId-/members/>`_.
   В maxo метод ``bot.add_members()`` помечен как устаревший. При HTTP 200
   он возвращает ``ModifyMembersResult`` даже при ``success=False``.
   В списке ``failed_user_ids`` указаны ID пользователей, которых не удалось
   добавить. Если MAX пропустил поле, в модели будет ``Omitted()``.
   Если MAX передал ``null``, в модели будет ``None``.

Предупреждения maxo
-------------------

Все предупреждения maxo наследуют ``MaxoWarning`` из ``maxo.warnings``.

- ``MaxoDeprecationWarning`` наследует также ``DeprecationWarning``.
  Его выдаёт, например, устаревший метод ``bot.start()``.
- ``MaxoRuntimeWarning`` наследует также ``RuntimeWarning``.
  Диалог выдаёт его при неподдерживаемом типе медиа.

Чтобы временно скрыть только предупреждения об устаревших вызовах maxo,
ограничьте действие фильтра блоком ``warnings.catch_warnings()``.

.. code-block:: python

    import warnings

    from maxo.warnings import MaxoDeprecationWarning

    with warnings.catch_warnings(action="ignore", category=MaxoDeprecationWarning):
        await bot.start()

Справочник
----------

.. automodule:: maxo.bot.methods
   :members:
   :undoc-members:
