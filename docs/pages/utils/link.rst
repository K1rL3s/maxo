Link Utility
============

Ссылка на сообщение по идентификатору
-------------------------------------

Для объекта ``Message`` используйте ``message_url(message)`` из ``maxo.utils.link``
или свойство ``message.generated_url``. Оба варианта берут ``recipient.chat_id``
и ``body.seq``. Если ``chat_id`` отсутствует, они возвращают ``None`` и не разбирают
``mid``.

Если у вас есть только строка ``mid``, функция ``mid_to_chatid_seq`` разбирает
один формат, восстановленный по наблюдениям. После префикса ``mid.`` идут
32 шестнадцатеричные цифры ASCII. Первые 16 задают ``chat_id`` со знаком,
остальные 16 - ``seq`` без знака. Буквы могут быть в любом регистре.
Обратная функция ``chatid_seq_to_mid`` всегда использует строчные буквы.
В `описании Message <https://dev.max.ru/docs-api/objects/Message/>`_
MAX указывает ``mid`` и ``seq`` отдельно и не гарантирует такую связь между ними.

.. code-block:: python

    from maxo.utils.link import chatid_seq_to_mid, id_to_message_url, mid_to_chatid_seq

    mid = "mid.ffffffffffffffff000000000000002a"
    chat_id, seq = mid_to_chatid_seq(mid)
    assert (chat_id, seq) == (-1, 42)
    assert chatid_seq_to_mid(chat_id, seq) == mid
    url = id_to_message_url(sequence_id=seq, chat_id=chat_id)
    assert url == "https://max.ru/c/-1/AAAAAAAAACo"

Если событие уже содержит ``chat_id``, используйте его. Например,
у ``MessageRemoved`` есть и ``chat_id``, и ``message_id``. Ссылки рассчитаны
на группы и каналы. Ссылка не гарантирует доступ к удалённому сообщению
или к личному диалогу.

Справочник
----------

.. automodule:: maxo.utils.link
   :members:
   :undoc-members:
   :show-inheritance: