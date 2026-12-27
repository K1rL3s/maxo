==================
Фоновые обновления
==================

Обычный ``DialogManager`` доступен во время обработки события. Если задача
продолжится после выхода из хендлера, заранее получите фоновый менеджер
через ``manager.bg()``. Он сохраняет привязку к текущему диалогу.
Вызов ``await bg.update(data)`` планирует обработку обновления и возвращает
управление, не дожидаясь, пока диспетчер обновит окно.

Счётчик в окне
==============

Команда ``/start`` открывает окно. После нажатия на «Старт» счётчик
обновляется раз в секунду. Группу задач создаёт приложение и передаёт
диспетчеру через ``task_group``.

.. code-block:: python

    import asyncio
    import os

    from maxo import Bot, Dispatcher
    from maxo.dialogs import Dialog, DialogManager, StartMode, Window, setup_dialogs
    from maxo.dialogs.widgets.kbd import Button
    from maxo.dialogs.widgets.text import Const, Jinja
    from maxo.fsm import State, StatesGroup
    from maxo.fsm.key_builder import DefaultKeyBuilder
    from maxo.routing.filters import CommandStart
    from maxo.types import MessageCallback, MessageCreated

    class Timer(StatesGroup):
        running = State()

    async def start_timer(
        callback: MessageCallback,
        button: Button,
        manager: DialogManager,
    ) -> None:
        bg = manager.bg()
        task_group: asyncio.TaskGroup = manager.middleware_data["task_group"]

        async def tick() -> None:
            for count in range(1, 11):
                await asyncio.sleep(1)
                await bg.update({"count": count})

        _ = task_group.create_task(tick())

    async def main() -> None:
        dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))

        @dp.message_created(CommandStart())
        async def start(update: MessageCreated, dialog_manager: DialogManager) -> None:
            await dialog_manager.start(Timer.running, mode=StartMode.RESET_STACK)

        dp.include(
            Dialog(
                Window(
                    Jinja("Счётчик: {{ dialog_data.count | default(0) }}"),
                    Button(Const("Старт"), id="start", on_click=start_timer),
                    state=Timer.running,
                ),
            ),
        )
        setup_dialogs(dp)
        async with asyncio.TaskGroup() as task_group:
            await dp.start_polling(Bot(os.environ["TOKEN"]), task_group=task_group)

    if __name__ == "__main__":
        asyncio.run(main())

В этом примере каждое нажатие запускает отдельный отсчёт. Если нужен только
один запуск, перед созданием задачи проверяйте и устанавливайте флаг
в ``manager.dialog_data``. После первого нажатия можно скрыть кнопку через ``when``.

Обновление из другого обработчика
==================================

``setup_dialogs(dp)`` возвращает ``BgManagerFactory``. Фабрику можно сохранить
для внешней задачи или запросить в хендлере по имени ``dialog_bg_factory``.
Если вы знаете, в каком чате запущен диалог, передайте его тип явно.
У ``bg()`` по умолчанию выбран групповой чат.

.. code-block:: python

    from maxo import Bot
    from maxo.dialogs import BgManagerFactory
    from maxo.enums import ChatType

    async def mark_ready(
        dialog_bg_factory: BgManagerFactory,
        bot: Bot,
        chat_id: int,
        user_id: int,
    ) -> None:
        bg = dialog_bg_factory.bg(
            bot=bot,
            chat_id=chat_id,
            user_id=user_id,
            chat_type=ChatType.DIALOG,
        )
        await bg.update({"status": "Готово"})

Здесь предполагается, что диалог уже открыт и его окно выводит
``dialog_data["status"]``. Чтобы запустить новый диалог, используйте
``await bg.start(state)``. Для стека канала передайте ``user_id=None``
и ``chat_type=ChatType.CHANNEL``. О настройке ключей для нескольких стеков
см. :doc:`../event-handling/fsm`.
