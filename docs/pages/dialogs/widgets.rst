========
Виджеты
========

Виджеты задают текст, кнопки и вложения :doc:`окна <windows_and_dialogs>`,
а также обрабатывают ввод пользователя. Данные для виджетов можно передать
через :doc:`геттер <data_and_context>`.

.. note::

    Если исходное сообщение удалили до того, как бот получил колбэк, в
    обработчике ``on_click`` поле ``callback.message`` может быть равно ``None``.
    В этом случае ``unsafe_message`` выбросит ``AttributeIsEmptyError``.
    Подробнее в :ref:`разделе про unsafe_* <message-callback-none>`.

Когда показывать виджет
=======================

Условие ``when`` управляет видимостью. Например,
``Const("Настройки", when="is_admin")`` проверяет значение
``data.get("is_admin")``. Если ключа нет или значение ложно, виджет скрыт.
Можно передать в ``when`` функцию, которая принимает ``data``, ``widget``
и ``manager`` и возвращает ``bool``. По умолчанию условие не задано.

В своём подклассе ``Text`` реализуйте асинхронный метод ``_render_text``,
а в подклассе ``Keyboard`` - ``_render_keyboard``. Унаследованные методы
``render_text`` и ``render_keyboard`` сами проверят ``when`` и вызовут ваш
метод, только если виджет виден.

Текстовые виджеты
=================

Const
-----

Статический текст, который не зависит от данных.

.. code-block:: python

    from maxo.dialogs.widgets.text import Const

    Const("Добро пожаловать в бота!")

Format
------

``Format`` подставляет значения из словаря данных окна через ``str.format_map()``.
Для приветствия геттер должен вернуть ``name`` и ``balance``.

.. code-block:: python

    from maxo.dialogs.widgets.text import Format

    Format("Привет, {name}! Твой баланс: {balance} ₽")

Jinja
-----

В шаблоне Jinja2 доступны условия и циклы. В примере геттер возвращает
``name`` и ``is_admin``. Подпись увидит только администратор.

.. code-block:: python

    from maxo.dialogs.widgets.text import Jinja

    Jinja("""
    Привет, {{ name }}!
    {% if is_admin %}🔑 Вы администратор{% endif %}
    """)

По умолчанию ``Jinja`` экранирует подставленные значения по правилам HTML
(``autoescape=True``). Параметр окна ``parse_mode`` это поведение не меняет.

- В режиме ``TextFormat.HTML`` значение ``a < b`` попадёт в разметку как
  ``a &lt; b``, а пользователь увидит исходный текст.
- В режиме ``TextFormat.MARKDOWN`` пользователь может увидеть ``&lt;``.
  Символы Markdown, например ``*`` и ``_``, останутся без экранирования.
- При ``parse_mode=None`` HTML-сущности останутся в тексте. Если
  ``parse_mode`` пропущен, учитывайте :doc:`настройку бота <../botapi/omitted>`.

Для приложения с обычным текстом можно отключить автоэкранирование
на всём диспетчере до запуска бота.

.. code-block:: python

    from maxo import Dispatcher
    from maxo.dialogs.widgets.text import setup_jinja
    from maxo.fsm.key_builder import DefaultKeyBuilder

    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))
    setup_jinja(dp, autoescape=False)

При такой настройке экранируйте пользовательские данные для выбранного
формата самостоятельно через :doc:`html.quote или md.quote <../botapi/text_formatting>`.
У ``Format`` и ``Const`` автоматического экранирования нет.

Multi и Case
------------

``Multi`` выводит несколько текстовых виджетов друг за другом.
``Case`` выбирает текст из словаря ``texts`` по ключу. При ``selector="lang"``
ключом служит ``data.get("lang")``. Если язык - ``"ru"``, пользователь увидит
«Привет!». Для остальных языков можно добавить вариант по умолчанию с
ключом ``...`` (``Ellipsis``). Без него неизвестный ключ вызовет ``KeyError``
при показе окна в боте.

Если установлено расширение ``maxo[magic_filter]``, можно передать
``selector=F["lang"]``, где ``F`` импортирован из ``magic_filter``.
В ``Case`` результат фильтра служит ключом, в ``when`` он приводится к ``bool``.

.. code-block:: python

    from maxo.dialogs.widgets.text import Case, Const, Format, Multi

    Multi(
        Const("Добро пожаловать!"),
        Format("Текущий язык: {lang}"),
    )

    Case(
        texts={
            "en": Const("Hello!"),
            "ru": Const("Привет!"),
            ...: Const("👋"),
        },
        selector="lang",
    )

Список с разбивкой на страницы
------------------------------

``List`` применяет шаблон к каждому элементу списка. Геттер окна может,
например, вернуть ``{"cities": ["Пермь", "Омск", "Рязань"]}``. Добавьте
в одно окно список и кнопки переключения страниц.

.. code-block:: python

    from maxo.dialogs.widgets.kbd import NumberedPager
    from maxo.dialogs.widgets.text import Format, List

    cities = List(Format("{pos}. {item}"), items="cities", id="cities", page_size=2)
    pages = NumberedPager(scroll="cities", id="city_pages")

На первой странице будут Пермь и Омск, на второй - Рязань.
При заданном ``page_size`` параметр ``id`` обязателен, иначе ``List`` выбросит
``ValueError``. Для каждого списка задайте свой ``id``. По этому ключу виджет
хранит номер страницы в ``widget_data``. В ``scroll`` укажите ``id`` нужного списка.

Клавиатурные виджеты
====================

Кнопки появляются под текстом сообщения. Для переходов между окнами есть
готовые кнопки. Если при нажатии нужно изменить данные или завершить диалог,
передайте в ``on_click`` свой обработчик.

Button
------

В примере обработчик завершает диалог. Диалог сам отвечает на колбэк
после обработки кнопки.

.. code-block:: python

    from maxo.dialogs.api.protocols import DialogManager
    from maxo.dialogs.widgets.kbd import Button
    from maxo.dialogs.widgets.text import Const
    from maxo.types import MessageCallback

    async def on_click(
        callback: MessageCallback, button: Button, manager: DialogManager
    ) -> None:
        await manager.done()

    Button(Const("Закрыть"), id="close", on_click=on_click)

Url
---

Кнопка-ссылка. При нажатии открывает URL.

.. code-block:: python

    from maxo.dialogs.widgets.kbd import Url
    from maxo.dialogs.widgets.text import Const

    Url(Const("Открыть сайт"), Const("https://example.com"))

Clipboard
---------

При нажатии ``Clipboard`` копирует указанный текст в буфер обмена.

.. code-block:: python

    from maxo.dialogs.widgets.kbd import Clipboard
    from maxo.dialogs.widgets.text import Const

    Clipboard(Const("Скопировать"), Const("Текст для копирования"))

Row, Column, Group
------------------

Группировка кнопок в строку, столбец или произвольную группу.

.. code-block:: python

    from maxo.dialogs import DialogManager
    from maxo.dialogs.widgets.kbd import Button, Column, Group, Row
    from maxo.dialogs.widgets.text import Const
    from maxo.types import MessageCallback

    async def on_click(
        callback: MessageCallback, button: Button, manager: DialogManager
    ) -> None:
        manager.dialog_data["choice"] = button.widget_id

    Row(
        Button(Const("Да"), id="yes", on_click=on_click),
        Button(Const("Нет"), id="no", on_click=on_click),
    )

    Column(
        Button(Const("Первый"), id="b1", on_click=on_click),
        Button(Const("Второй"), id="b2", on_click=on_click),
        Button(Const("Третий"), id="b3", on_click=on_click),
    )

    Group(
        Button(Const("A"), id="a", on_click=on_click),
        Button(Const("B"), id="b", on_click=on_click),
        Button(Const("C"), id="c", on_click=on_click),
        Button(Const("D"), id="d", on_click=on_click),
        width=2,
    )

Select
------

Для списка выбора геттер возвращает, например,
``{"fruits": [("apple", "Яблоко"), ("banana", "Банан")]}``. Первое поле
пары служит идентификатором, второе - подписью кнопки.

.. code-block:: python

    from maxo.dialogs.api.protocols import DialogManager
    from maxo.dialogs.widgets.kbd import Select
    from maxo.dialogs.widgets.text import Format
    from maxo.types import MessageCallback

    async def on_fruit_selected(
        callback: MessageCallback,
        widget: Select[str],
        manager: DialogManager,
        item_id: str,
    ) -> None:
        manager.dialog_data["fruit"] = item_id

    Select(
        Format("{item[1]}"),
        id="fruit_select",
        item_id_getter=lambda item: item[0],
        items="fruits",
        on_click=on_fruit_selected,
    )

Radio
-----

``Radio`` позволяет выбрать один элемент списка. Первый шаблон задаёт подпись
выбранного элемента, второй - всех остальных.

.. code-block:: python

    from maxo.dialogs.widgets.kbd import Radio
    from maxo.dialogs.widgets.text import Format

    Radio(
        Format("✅ {item[1]}"),
        Format("  {item[1]}"),
        id="lang_radio",
        item_id_getter=lambda item: item[0],
        items="languages",
    )

ConfirmButton
-------------

После первого нажатия ``ConfirmButton`` показывает кнопки «Отмена» и
«Подтвердить». Над ними можно вывести предупреждение. При выборе действия
виджет вызывает соответствующий обработчик, если он задан.

Использование
^^^^^^^^^^^^^

.. code-block:: python

    from maxo.dialogs.api.protocols import DialogManager
    from maxo.dialogs.widgets.kbd import ConfirmButton
    from maxo.dialogs.widgets.text import Const
    from maxo.types import MessageCallback

    async def on_confirm(
        callback: MessageCallback,
        widget: ConfirmButton,
        manager: DialogManager,
    ) -> None:
        await manager.done(result=True)

    async def on_cancel(
        callback: MessageCallback,
        widget: ConfirmButton,
        manager: DialogManager,
    ) -> None:
        await manager.done(result=False)

    ConfirmButton(
        id="delete_btn",
        primary_text=Const("🗑 Удалить"),
        confirm_text=Const("✅ Да, удалить"),
        cancel_text=Const("❌ Отмена"),
        warning_text=Const("⚠️ Вы уверены?"),
        on_confirm=on_confirm,
        on_cancel=on_cancel,
    )

    ConfirmButton(
        id="buy_btn",
        primary_text=Const("🛒 Купить"),
        confirm_text=Const("✅ Купить"),
        cancel_text=Const("❌ Нет"),
        warning_text=None,
        on_confirm=on_confirm,
        on_cancel=None,
    )

Параметры
^^^^^^^^^

- Задайте каждой кнопке свой ``id``. Видимость кнопки можно ограничить через ``when``.
- В ``primary_text``, ``confirm_text`` и ``cancel_text`` передайте текстовые виджеты
  для исходной кнопки, подтверждения и отмены. Если задать ``warning_text``,
  над кнопками появится отдельный ряд с предупреждением.
- В ``on_confirm`` и ``on_cancel`` можно передать асинхронную функцию с тремя
  аргументами, как в примере, или объект ``WidgetEventProcessor`` из
  ``maxo.dialogs.widgets.widget_event``. По умолчанию оба обработчика равны
  ``None``. В примере при отмене покупки кнопка вернётся в исходное состояние.
- По умолчанию кнопки стоят в одном ряду, отмена идёт первой. Чтобы поменять
  порядок, укажите ``confirm_first=True``. Чтобы вывести кнопки в разных рядах,
  укажите ``oneline=False``.

Переходы между окнами
^^^^^^^^^^^^^^^^^^^^^

Виджет определяет шаг подтверждения по ``payload`` кнопки и не записывает
его в данные диалога. При переходе через ``SwitchTo``, ``Next`` или ``Back``
и возврате в исходное окно виджет снова покажет ``primary_text``. Если
разместить обе кнопки из примера в одном окне, подтверждения будет ждать
только нажатая кнопка. Виджет отличает свой колбэк по уникальному ``id``.

TimeSelect
----------

В ``TimeSelect`` часы и минуты выбирают отдельно. Пока пользователь выбрал
только одно значение, в ``on_value_changed`` приходит ``None``.

Использование
^^^^^^^^^^^^^

.. code-block:: python

    from datetime import time

    from maxo.dialogs import ChatEvent, Dialog, DialogManager, Window
    from maxo.dialogs.widgets.kbd import ManagedTimeSelect, TimeSelect
    from maxo.dialogs.widgets.text import Const
    from maxo.fsm import State, StatesGroup


    class MySG(StatesGroup):
        time_selection = State()

    async def on_time_selected(
        event: ChatEvent,
        counter: ManagedTimeSelect,
        dialog_manager: DialogManager,
        value: time | None,
    ) -> None:
        if value is None:
            return
        dialog_manager.dialog_data["selected_time"] = value.isoformat()

    dialog = Dialog(
        Window(
            Const("Выберите время:"),
            TimeSelect(
                id="time_selector",
                on_value_changed=on_time_selected,
            ),
            state=MySG.time_selection,
        )
    )

Параметры
^^^^^^^^^

- У каждого виджета свой ``id``. Параметр ``when`` управляет его видимостью.
- За заголовки отвечают ``hour_header`` и ``minute_header``. По умолчанию это
  ``Const("Hour")`` и ``Const("Minute")``. Чтобы перевести их, передайте
  ``Const("Часы")`` и ``Const("Минуты")``.
- Подписи кнопок задают ``button_text`` и ``button_selected_text``. По умолчанию
  у обычной кнопки шаблон ``Format("{value}")``, у выбранной - ``Format("[{value}]")``.
- ``hour_width`` и ``minute_width`` задают число кнопок в ряду, по умолчанию 6.
  Шаг в минутах ``minute_precision`` по умолчанию равен 5. Все три значения
  должны быть положительными.

Обработчики ``on_hour_click`` и ``on_minute_click`` получают выбранный час или
минуту в аргументе ``value: int``. После записи выбора виджет вызывает
``on_value_changed`` с ``value: time | None``. Остальные аргументы у всех трёх
функций совпадают. Сохраните имена ``event``, ``counter``, ``dialog_manager`` и
``value`` из примера, чтобы сигнатуры соответствовали протоколам ``OnClick`` и
``OnValueChanged`` при проверке mypy.

Управление виджетом (ManagedTimeSelect)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

В обработчике ``on_time_selected`` объект ``ManagedTimeSelect`` приходит
в аргументе ``counter``. В другом обработчике найдите его по идентификатору.
Метод ``get_value()`` возвращает время или ``None``. Изменение значения
асинхронно и вызывает ``on_value_changed``.

.. code-block:: python

    from datetime import time

    from maxo.dialogs import DialogManager
    from maxo.dialogs.widgets.kbd import ManagedTimeSelect

    async def set_default_time(manager: DialogManager) -> None:
        widget = manager.find("time_selector")
        if isinstance(widget, ManagedTimeSelect) and widget.get_value() is None:
            await widget.set_value(time(9, 0))

В ``on_time_selected`` вызов ``value.isoformat()`` превращает время в строку
для записи в JSON. Восстановить время можно через ``time.fromisoformat``.

Навигационные кнопки
--------------------

``Next`` и ``Back`` переключают окна по порядку, а ``SwitchTo`` открывает
указанное окно. Подробнее о :doc:`переходах <transitions>`.

.. code-block:: python

    from maxo.dialogs.widgets.kbd import Back, Next, SwitchTo
    from maxo.dialogs.widgets.text import Const
    from maxo.fsm import State, StatesGroup

    class Menu(StatesGroup):
        main = State()
        settings = State()

    Next(Const("Далее →"), id="next")

    Back(Const("← Назад"), id="back")

    SwitchTo(Const("В настройки"), id="to_settings", state=Menu.settings)

Прочие виджеты
==============

DynamicMedia / StaticMedia
--------------------------

Окно может содержать медиа (фото, видео, файл). ``StaticMedia`` задаёт медиа прямо
в окне, ``DynamicMedia`` берёт его из данных геттера по ключу.

Геттер для ``DynamicMedia`` возвращает список ``MediaAttachment``.
Укажите файл на диске (``path``) или уже загруженное медиа (``media_id``).
Ссылку ``url`` можно передать только для изображения (``AttachmentType.IMAGE``).
Для других типов попытка отправки по URL вызовет ``ValueError``.

В примере оба изображения лежат в ``examples/files``. Запускайте бота
из корня репозитория или подставьте свои пути.

.. code-block:: python

    from maxo.dialogs import Window
    from maxo.dialogs.api.entities import MediaAttachment
    from maxo.dialogs.widgets.media import DynamicMedia, StaticMedia
    from maxo.dialogs.widgets.text import Const
    from maxo.enums import AttachmentType
    from maxo.fsm import State, StatesGroup

    class Gallery(StatesGroup):
        main = State()
        static = State()

    async def media_getter(**kwargs: object) -> dict[str, list[MediaAttachment]]:
        return {
            "photo": [
                MediaAttachment(
                    AttachmentType.IMAGE,
                    path="examples/files/low-watermelon.png",
                ),
            ],
        }

    Window(
        DynamicMedia("photo"),
        Const("Фото из геттера"),
        state=Gallery.main,
        getter=media_getter,
    )

    Window(
        StaticMedia(path="examples/files/watermelon.jpg"),
        Const("Фотография из файла"),
        state=Gallery.static,
    )

MessageInput
------------

По умолчанию ``MessageInput`` передаёт обработчику все сообщения, пока
открыто окно. Для имени подойдут только сообщения с непустым текстом,
включая подписи к вложениям. Укажите ``content_types=AttachmentType.TEXT``.
Для нескольких типов можно передать список.

.. code-block:: python

    from maxo.dialogs import Dialog, DialogManager, Window
    from maxo.dialogs.widgets.input import MessageInput
    from maxo.dialogs.widgets.text import Const, Format
    from maxo.enums import AttachmentType
    from maxo.fsm import State, StatesGroup
    from maxo.types import MessageCreated

    class Form(StatesGroup):
        name = State()
        summary = State()

    async def on_message(
        message: MessageCreated, widget: MessageInput, manager: DialogManager
    ) -> None:
        manager.dialog_data["name"] = message.text
        await manager.next()

    dialog = Dialog(
        Window(
            Const("Введите имя"),
            MessageInput(on_message, content_types=AttachmentType.TEXT),
            state=Form.name,
        ),
        Window(
            Format("Привет, {dialog_data[name]}!"),
            parse_mode=None,
            state=Form.summary,
        ),
    )
