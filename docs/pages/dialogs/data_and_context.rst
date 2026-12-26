=================
Данные и контекст
=================

При отрисовке окна менеджер собирает словарь данных для виджетов. В нём
уже есть ``event``, ``middleware_data``, ``start_data`` и ``dialog_data``.
Поля из геттеров дополняют этот словарь.

Геттеры окна и диалога
======================

Общие значения вынесите в геттер диалога. Геттер окна вызывается после
него и может заменить значение с тем же ключом. Например, название
приложения нужно в обоих окнах, а подробное описание - только во втором.

.. code-block:: python

    from maxo.dialogs import Dialog, Window
    from maxo.dialogs.widgets.kbd import Back, Next
    from maxo.dialogs.widgets.text import Format
    from maxo.fsm import State, StatesGroup

    class Menu(StatesGroup):
        main = State()
        details = State()

    async def common_getter(**kwargs: object) -> dict[str, str]:
        return {"app_name": "Афиша", "version": "1.0"}

    async def details_getter(**kwargs: object) -> dict[str, str]:
        return {"info": "Расписание сеансов на сегодня"}

    dialog = Dialog(
        Window(
            Format("{app_name} v{version}"),
            Next(),
            state=Menu.main,
        ),
        Window(
            Format("{app_name}: {info}"),
            Back(),
            state=Menu.details,
            getter=details_getter,
        ),
        getter=common_getter,
    )

Данные из контекста
===================

При вызове геттера maxo передаёт содержимое ``manager.middleware_data``
именованными аргументами. Укажите нужные параметры по имени, а остальные
примите через ``**kwargs``. Например, ``update_context`` содержит сведения
о пользователе. Если отправителя нет, можно вывести общее приветствие.

.. code-block:: python

    from maxo.routing.middlewares.update_context import UpdateContext

    async def greeting(
        update_context: UpdateContext, **kwargs: object
    ) -> dict[str, str]:
        user = update_context.user
        return {"name": user.first_name if user is not None else "гость"}

Таким же способом доступны данные приложения и
:doc:`мидлварей <../event-handling/middlewares>`. Если геттер нужен при
обновлении разных окон, убедитесь, что все сценарии передают нужный ключ.

Данные при запуске
==================

``start_data`` получает значение аргумента ``data`` при
``await manager.start(state, data=...)``. Это может быть словарь, список,
число, строка или ``None``. По умолчанию данных нет. Словари и списки
остаются изменяемыми. Для промежуточных ответов пользователя удобнее
выделить ``dialog_data``.

.. code-block:: python

    from maxo import Router
    from maxo.dialogs import Dialog, DialogManager, Window
    from maxo.dialogs.widgets.text import Format
    from maxo.fsm import State, StatesGroup
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated

    class Profile(StatesGroup):
        main = State()

    router = Router()

    @router.message_created(Command("profile"))
    async def show_profile(
        update: MessageCreated, dialog_manager: DialogManager
    ) -> None:
        await dialog_manager.start(Profile.main, data={"user_id": update.user_id})

    async def profile_getter(
        dialog_manager: DialogManager, **kwargs: object
    ) -> dict[str, str]:
        data = dialog_manager.start_data
        user_id = data.get("user_id") if isinstance(data, dict) else None
        return {"user_id": str(user_id) if user_id is not None else "не указан"}

    router.include(
        Dialog(
            Window(
                Format("ID пользователя: {user_id}"),
                state=Profile.main,
                getter=profile_getter,
            ),
        ),
    )

Данные между окнами
===================

``dialog_data`` - словарь одного запущенного диалога. У вложенного диалога
свой словарь. Нужные ему значения передайте в ``data`` при запуске. Результат
можно вернуть в родительский диалог через :doc:`done(result) <transitions>`.

.. code-block:: python

    from maxo.dialogs import DialogManager
    from maxo.dialogs.widgets.input import MessageInput
    from maxo.types import MessageCreated

    async def on_name_input(
        update: MessageCreated, widget: MessageInput, manager: DialogManager
    ) -> None:
        if update.text:
            manager.dialog_data["name"] = update.text
            await manager.next()

    async def summary_getter(
        dialog_manager: DialogManager, **kwargs: object
    ) -> dict[str, str]:
        return {"name": dialog_manager.dialog_data.get("name", "-")}

Если используете Redis или ``JsonMemoryStorage``, храните значения, которые
можно записать в JSON. Например, время можно сохранить через
``value.isoformat()``. Объекты сервисов передавайте через контекст.
