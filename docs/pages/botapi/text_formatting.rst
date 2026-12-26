=======================
Форматирование текста
=======================

Укажите режим разметки в параметре ``format`` при отправке. Если у бота
настроен :doc:`формат по умолчанию <omitted>`, передайте ``format=None``
для сообщения без разметки.

Как экранировать пользовательский текст
========================================

``html`` и ``md`` из ``maxo`` помогают собрать короткое сообщение.
Сначала экранируйте текст пользователя через ``quote``, затем добавьте
оформление. Метод ``strong`` сам по себе только добавляет разметку.

.. code-block:: python

    from maxo import html, md

    assert html.strong(html.quote("a < b")) == "<b>a &lt; b</b>"
    assert md.strong(md.quote("a_b")) == r"**a\_b**"

``html.quote`` заменяет ``&``, ``<`` и ``>`` в тексте. Для атрибутов HTML
он не подходит, поскольку оставляет кавычки без изменений.
``md.quote`` ставит обратную косую черту перед метасимволами Markdown.

.. code-block:: python

    from maxo import Router, html, md
    from maxo.enums import TextFormat
    from maxo.types import MessageCreated

    router = Router()

    @router.message_created()
    async def show_formats(update: MessageCreated) -> None:
        text = update.text or "Текста нет"
        await update.answer_text(html.strong(html.quote(text)), format=TextFormat.HTML)
        await update.answer_text(md.strong(md.quote(text)), format=TextFormat.MARKDOWN)

Оба объекта поддерживают также ``emphasized``, ``underline``,
``strikethrough``, ``monospaced``, ``heading``, ``highlighted``,
``blockquote`` и ``link(value, link)``.

Как прочитать разметку сообщения
================================

В теле сообщения ``update.message.body`` поле ``text`` содержит текст,
а ``markup`` описывает его оформление. Свойства ``body.html_text`` и
``body.md_text`` восстанавливают разметку по этим данным. Если сервер
пропустил элемент в ``markup``, восстановить его по тексту нельзя.

Поддерживаемые форматы
=======================

В таблице приведены примеры синтаксиса. См. также
`форматирование в MAX Bot API <https://dev.max.ru/docs-api/use-cases/sending-messages/text-formatting>`_.

.. list-table::
   :header-rows: 1
   :widths: 20 30 25 25

   * - Элемент
     - HTML
     - Markdown
     - Примечание
   * - Жирный
     - ``<b>текст</b>``
     - ``**текст**``
     -
   * - Курсив
     - ``<i>текст</i>``
     - ``_текст_``
     -
   * - Подчёркнутый
     - ``<u>текст</u>``
     - ``++текст++``
     -
   * - Зачёркнутый
     - ``<s>текст</s>``
     - ``~~текст~~``
     -
   * - Заголовок
     - ``<h1>текст</h1>``
     - ``# текст``
     - ``HeadingMarkup`` не хранит уровень
   * - Выделение
     - ``<mark>текст</mark>``
     - ``^^текст^^``
     - Отображение зависит от клиента
   * - Моноширинный
     - ``<pre>текст</pre>``
     - ```текст```
     - Отображение зависит от клиента
   * - Цитата
     - ``<blockquote>текст</blockquote>``
     - ``> текст``
     - Может отсутствовать в ``markup``
   * - Ссылка
     - ``<a href="url">текст</a>``
     - ``[текст](url)``
     -
   * - Упоминание
     - ``<a href="max://user/ID">Полное имя</a>``
     - ``[Полное имя](max://user/ID)``
     - текст ссылки должен быть полным именем

По `наблюдениям из отчёта о работе клиентов <https://github.com/K1rL3s/maxo/issues/386>`_,
заголовки от ``h1`` до ``h6`` и от ``#`` до ``###`` выглядели одинаково. Клиент
показывал цитату, хотя сервер возвращал пустой список разметки. При
повторной отправке через ``body.html_text`` или ``body.md_text`` в этом
случае останется только текст цитаты. В веб-версии и настольном клиенте
выделение и моноширинный шрифт могут выглядеть как обычный текст.

Text API (``maxo.utils.formatting``)
=====================================

В ``maxo.utils.formatting`` можно собрать сообщение из фрагментов текста
и применить форматирование к каждому из них.

Классы разметки
---------------

* ``Text`` - базовый контейнер, принимает произвольные узлы
* ``Bold``, ``Italic``, ``Underline``, ``Strikethrough``, ``Monospaced``, ``BlockQuote``, ``Heading``, ``Highlighted`` - обёртки форматирования
* ``Link(*body, url="https://...")`` - ссылка
* ``Mention("Полное имя", user_id=123)`` - упоминание (текст должен быть полным именем)

.. code-block:: python

    from maxo.utils.formatting import Bold, Italic, Link, Mention

    text = Bold("Важное ", Italic("сообщение"), "!")
    link = Link("Библиотека maxo", url="https://github.com/K1rL3s/maxo")
    mention = Mention("Иван Иванов", user_id=1234567890)

Рендеринг и отправка
---------------------

Преобразуйте объект ``Text`` в строку с помощью ``.as_html()`` или
``.as_markdown()``. При отправке укажите соответствующий формат.

.. code-block:: python

    from maxo.enums import TextFormat
    from maxo.types import MessageCreated
    from maxo.utils.formatting import Bold, Italic

    async def send_example(message: MessageCreated) -> None:
        text = Bold("Привет, ", Italic("мир"), "!")

        await message.answer_text(text.as_html(), format=TextFormat.HTML)

        await message.answer_text(text.as_markdown(), format=TextFormat.MARKDOWN)

Чтобы отправить текст без разметки, вызовите
``await message.answer_text(**text.as_kwargs())``. По умолчанию метод
``.as_kwargs()`` возвращает ``{"text": "...", "format": None}`` без ``entities``.

Вспомогательные функции
------------------------

* ``as_line(*items, end="\n", sep="")`` - строка с разделителем и ``\n`` в конце
* ``as_list(*items, sep="\n")`` - элементы через ``\n``
* ``as_marked_list(*items, marker="- ")`` - список с маркером
* ``as_numbered_list(*items, start=1, fmt="{}. ")`` - нумерованный список
* ``as_section(title, *body)`` - секция с заголовком
* ``as_marked_section(title, *body, marker="- ")`` - секция с маркированным списком
* ``as_numbered_section(title, *body, start=1, fmt="{}. ")`` - секция с нумерованным списком
* ``as_key_value(key, value)`` - строка вида ``<b>key:</b> value``

.. code-block:: python

    from maxo.enums import TextFormat
    from maxo.types import MessageCreated
    from maxo.utils.formatting import Bold, as_key_value, as_list, as_marked_list

    async def send_example(message: MessageCreated) -> None:
        report = as_list(
            Bold("Отчёт"),
            as_key_value("Статус", "активен"),
            as_marked_list("Пункт 1", "Пункт 2", "Пункт 3"),
        )
        await message.answer_text(report.as_html(), format=TextFormat.HTML)

Справочник декораторов текста
==============================

.. autodata:: maxo.utils.text_decorations.html_decoration
   :no-value:

   Экземпляр ``HtmlDecoration``, доступный как ``maxo.html``.

.. autodata:: maxo.utils.text_decorations.markdown_decoration
   :no-value:

   Экземпляр ``MarkdownDecoration``, доступный как ``maxo.md``.

.. autoclass:: maxo.utils.text_decorations.TextDecoration
   :members:
   :undoc-members:

.. autoclass:: maxo.utils.text_decorations.HtmlDecoration
   :members:
   :undoc-members:

.. autoclass:: maxo.utils.text_decorations.MarkdownDecoration
   :members:
   :undoc-members:

.. autofunction:: maxo.utils.text_decorations.add_surrogates

   Преобразует строку в байты UTF-16LE.

.. autofunction:: maxo.utils.text_decorations.remove_surrogates

   Декодирует байты UTF-16LE в строку.
