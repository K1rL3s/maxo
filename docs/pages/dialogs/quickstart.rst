=============
Быстрый старт
=============

.. meta::
   :description: Первое меню maxo.dialogs для бота MAX. Регистрация окна, кнопки и обработчика команды /start.
   :keywords: maxo dialogs, диалоги бот max, aiogram_dialog max.ru, окна и состояния, виджеты бот, FSM диалоги

Первое меню
===========

Укажите токен в переменной окружения ``TOKEN``, запустите скрипт и отправьте
боту ``/start``. Откроется меню с кнопкой «Закрыть».

.. code-block:: python

    import os

    from maxo import Bot, Dispatcher
    from maxo.dialogs import Dialog, DialogManager, StartMode, Window, setup_dialogs
    from maxo.dialogs.widgets.kbd import Button
    from maxo.dialogs.widgets.text import Const
    from maxo.fsm import State, StatesGroup
    from maxo.fsm.key_builder import DefaultKeyBuilder
    from maxo.routing.filters import CommandStart
    from maxo.types import MessageCallback, MessageCreated

    class Menu(StatesGroup):
        main = State()

    async def close_menu(
        callback: MessageCallback,
        button: Button,
        manager: DialogManager,
    ) -> None:
        await manager.done()

    dialog = Dialog(
        Window(
            Const("Главное меню"),
            Button(Const("Закрыть"), id="close", on_click=close_menu),
            state=Menu.main,
        ),
    )
    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))

    @dp.message_created(CommandStart())
    async def start(update: MessageCreated, dialog_manager: DialogManager) -> None:
        await dialog_manager.start(Menu.main, mode=StartMode.RESET_STACK)

    dp.include(dialog)
    setup_dialogs(dp)

    if __name__ == "__main__":
        dp.run_polling(Bot(os.environ["TOKEN"]))

Как устроен пример
==================

Каждому :doc:`окну <windows_and_dialogs>` соответствует состояние в
``StatesGroup``. По команде ``/start`` менеджер очищает стек и открывает
окно ``Menu.main``. Кнопка вызывает ``manager.done()``, чтобы завершить
диалог. После обработки кнопки диалог сам отвечает на колбэк. Повторно
вызывать ``callback_answer()`` в ``on_click`` не нужно.

Подключите все диалоги к роутерам до вызова ``setup_dialogs(dp)``.
Для хранения стеков и контекстов укажите ``with_destiny=True`` в
:doc:`настройках FSM <../event-handling/fsm>`. Если передаёте хранилище
явно, настройте его собственный ``key_builder``.

Следующий шаг - добавить :doc:`переходы между окнами <transitions>` и
:doc:`проверить их без подключения к MAX <testing>`.
