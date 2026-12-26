=====================
Тестирование диалогов
=====================

``BotClient`` имитирует сообщения пользователя и нажатия кнопок.
``MockMessageManager`` сохраняет отрисованные окна и ответы на колбэки.
``JsonMemoryStorage`` хранит данные в памяти и проверяет, что их можно
записать в JSON. Для теста не нужны токен, Redis и подключение к MAX.

Проверка перехода между окнами
==============================

Выполните ``pip install maxo pytest pytest-asyncio``, сохраните пример в
``test_menu.py`` и запустите тест командой ``python -m pytest test_menu.py``.
Тест открывает меню по команде ``/start``, нажимает кнопку «Подробнее» и
проверяет ответ на колбэк и текст нового окна.

.. code-block:: python

    import pytest

    from maxo import Dispatcher
    from maxo.dialogs import Dialog, DialogManager, Window, setup_dialogs
    from maxo.dialogs.test_tools import BotClient, MockMessageManager
    from maxo.dialogs.test_tools.keyboard import InlineButtonTextLocator
    from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
    from maxo.dialogs.widgets.kbd import Back, Next
    from maxo.dialogs.widgets.text import Const
    from maxo.fsm import State, StatesGroup
    from maxo.fsm.key_builder import DefaultKeyBuilder
    from maxo.routing.filters import CommandStart
    from maxo.routing.signals import (
        AfterShutdown,
        AfterStartup,
        BeforeShutdown,
        BeforeStartup,
    )
    from maxo.types import MessageCreated

    class Menu(StatesGroup):
        main = State()
        detail = State()

    async def start(update: MessageCreated, dialog_manager: DialogManager) -> None:
        await dialog_manager.start(Menu.main)

    @pytest.mark.asyncio
    async def test_details() -> None:
        dialog = Dialog(
            Window(
                Const("Главное меню"),
                Next(Const("Подробнее"), id="details"),
                state=Menu.main,
            ),
            Window(Const("Детальная страница"), Back(), state=Menu.detail),
        )
        dp = Dispatcher(
            storage=JsonMemoryStorage(),
            key_builder=DefaultKeyBuilder(with_destiny=True),
        )
        dp.message_created.handler(start, CommandStart())
        dp.include(dialog)
        messages = MockMessageManager()
        setup_dialogs(dp, message_manager=messages)
        client = BotClient(dp)

        await dp.feed_signal(BeforeStartup(), client.bot)
        await dp.feed_signal(AfterStartup(), client.bot)
        try:
            await client.send("/start")
            menu = messages.one_message()
            assert menu.body.text == "Главное меню"

            messages.reset_history()
            callback_id = await client.click(menu, InlineButtonTextLocator("Подробнее"))
            messages.assert_answered(callback_id)
            assert messages.one_message().body.text == "Детальная страница"
        finally:
            await dp.feed_signal(BeforeShutdown(), client.bot)
            await dp.feed_signal(AfterShutdown(), client.bot)

Зачем нужны сигналы
===================

Регистрация диалога через ``dp.include(dialog)`` сама по себе не запускает
его по команде. Нужен обработчик ``CommandStart()``, который вызовет
``dialog_manager.start(...)``. Подключите все диалоги перед ``setup_dialogs(dp)``.

В приложении сигналы отправляет транспорт, а в тесте их нужно отправить
вручную. На ``BeforeStartup`` диспетчер настраивает мидлвари дочерних
роутеров, на ``AfterStartup`` обновляется реестр диалогов. Если пропустить
запуск, обработчик кнопки может не получить ``dialog_manager``.

Для каждого теста создавайте новые диалог, диспетчер и хранилище. Общую
настройку можно вынести в фикстуру pytest с областью действия ``function``.
Вызов ``reset_history()`` очищает только историю сообщений и ответов на
колбэки. Состояние диалога и данные пользователя сохраняются.

Как проверить кнопки
====================

Метод ``messages.one_message()`` проверяет, что в истории ровно одно
сообщение, и возвращает его. Если их несколько, используйте
``messages.last_message()``. Клавиатура доступна в ``message.body.keyboard``.

Для ``client.click(message, locator)`` выберите локатор из
``maxo.dialogs.test_tools.keyboard``.

- ``InlineButtonTextLocator("Подробнее")`` ищет кнопку по подписи.
- ``InlineButtonPositionLocator(row=0, column=0)`` берёт первую кнопку
  первого ряда. Нумерация начинается с нуля.
- ``InlineButtonDataLocator(...)`` проверяет весь payload кнопки колбэка,
  включая идентификатор экземпляра диалога.

Локаторы по тексту и данным используют ``re.fullmatch``. Если в подписи есть
символы регулярного выражения, передайте её через ``re.escape``.

Пример без pytest можно скачать и запустить как обычный скрипт
:download:`examples/dialogs_testing.py <../../../examples/dialogs_testing.py>`.

Как проверить вложения
======================

После показа окна с ``StaticMedia`` или ``DynamicMedia`` получите последнее
сообщение через ``MockMessageManager.last_message()``. Фото и видео доступны
списками в ``message.body.photo`` и ``message.body.video``. Свойства
``message.body.audio`` и ``message.body.file`` возвращают первое вложение
нужного типа или ``None``.

``MockMessageManager`` не читает файлы и не отправляет их в MAX. Имя файла
он берёт из пути, а если пути нет, подставляет ``"file"``. В поле ``size``
всегда стоит 0. Для проверки ``payload.token`` задайте ``media_id``
в ``MediaAttachment``. Без него менеджер создаёт случайный токен.
