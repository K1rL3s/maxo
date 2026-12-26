Участники чата
==============

``ChatMembersIterator`` запрашивает страницы через ``bot.get_members`` и
выдаёт участников по одному. Бот должен быть администратором группового
чата или канала. Импортируйте итератор из модуля ``chat_members``.

.. code-block:: python

    from maxo import Bot
    from maxo.utils.iterators.chat_members import ChatMembersIterator

    async def count_people(bot: Bot, chat_id: int) -> int:
        people = 0
        async for member in ChatMembersIterator(bot, chat_id, count=20):
            if not member.is_bot:
                people += 1
        return people

``count`` задаёт размер страницы (по умолчанию 20). Когда участники текущей
страницы закончатся, итератор возьмёт ``marker`` из ответа для следующего
запроса. Обход заканчивается, если страница пуста или в ответе нет маркера
следующей страницы.

Если нужны только конкретные участники, передайте ``user_ids=[...]``.
По контракту ``GetMembers`` в этом режиме сервер игнорирует ``count`` и
``marker``. Для ручной работы со страницами используйте
``await bot.get_members(chat_id=chat_id, count=20)``.

``ChatsIterator`` устарел вместе с :doc:`методом GetChats <../botapi/methods>`.
