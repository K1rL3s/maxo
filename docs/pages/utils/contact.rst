Проверка контакта
=================

Когда пользователь делится своим номером через кнопку ``request_contact``,
в ``ContactAttachmentPayload`` приходят ``vcf_info`` и ``hash``. ``hash`` - это
HMAC-SHA256 от ``vcf_info`` с токеном бота в качестве ключа, в hex. Совпадение
подтверждает, что номер привязан к аккаунту отправителя в MAX. У контакта,
отправленного из меню вложений или пересланного, ``hash`` нет, и проверка
возвращает ``False``.

.. code-block:: python

    from maxo import Bot, Router
    from maxo.types import MessageCreated
    from maxo.utils.contact import check_contact_hash

    router = Router()


    @router.message_created()
    async def on_message(update: MessageCreated, bot: Bot) -> None:
        contact = update.message.body.contact
        if contact is None or not check_contact_hash(bot.token, contact.payload):
            return
        if contact.payload.phone is not None:
            await update.answer_text("Номер получен")

Как получить номер и имя
------------------------

Свойства ``contact.payload.phone`` и ``contact.payload.full_name`` читают из
``vcf_info`` первый непустой номер (``TEL``) и первое непустое имя (``FN``).
Если карточки или нужного поля нет, соответствующее свойство вернёт ``None``.
Разбор карточки не проверяет номер и не заменяет ``check_contact_hash``.
Для проверки нужен исходный текст ``vcf_info`` без изменений.

Если нужны сразу несколько полей, разберите карточку один раз.
Функция ``parse_vcf_info`` возвращает ``VcfInfo``. В ``phones`` хранятся все номера
в исходном порядке. В словаре ``fields`` каждому имени поля в верхнем регистре
соответствует список значений. Группы и параметры в ключ не входят.

.. code-block:: python

    from maxo.utils import parse_vcf_info

    card = "BEGIN:VCARD\r\nFN:Анна\r\nTEL;TYPE=cell:tel:+1-555-0101\r\nEND:VCARD"
    info = parse_vcf_info(card)
    assert info.full_name == "Анна"
    assert info.phones == ["+1-555-0101"]
    assert info.fields["TEL"] == info.phones

Функция читает первую карточку от ``BEGIN:VCARD`` до ``END:VCARD``.
Она распознаёт переносы LF и CRLF и склеивает строки продолжения с пробелом
или табуляцией. Поля с параметром ``ENCODING`` пропускает вместе со строками
продолжения в формате quoted-printable. Незавершённая или вложенная карточка
даёт пустой результат. Из ``TEL`` функция убирает префикс ``tel:``, сохраняя
знаки и пробелы внутри номера.

.. automodule:: maxo.utils.contact
   :members:
   :undoc-members:
