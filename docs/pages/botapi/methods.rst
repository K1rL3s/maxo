Methods
=======

Для вызова метода используйте ``await bot.send_message(...)`` или передайте
экземпляр метода из ``maxo.methods`` в ``await bot.call_method(...)``.
См. :doc:`bot` и :doc:`omitted`.

.. warning::

   ``AddMembers``, ``DeleteChat``, ``GetChatByLink``, ``GetChats`` и ``EditBotInfo``
   оставлены для совместимости. MAX больше не поддерживает эти вызовы.
   Для установки команд используйте ``EditMyCommands`` (``bot.edit_my_commands``).

.. automodule:: maxo.bot.methods
   :members:
   :undoc-members:
