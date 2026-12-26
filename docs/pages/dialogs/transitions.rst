=====================
Переходы и навигация
=====================

При переходе между окнами через ``switch_to()`` данные в ``dialog_data``
сохраняются. Если форме нужен свой контекст, откройте её как вложенный
диалог через ``start()`` и верните результат через ``done()``.

Управление DialogManager
========================

Добавьте параметр ``dialog_manager: DialogManager`` в обработчик события.
Кнопка ``Button`` передаёт менеджер в ``on_click`` третьим аргументом.

- ``start(state, data, mode)`` открывает диалог и передаёт ему ``data`` как
  ``start_data``.
- ``switch_to(state)`` меняет окно внутри текущего диалога. Если передать
  состояние из другой группы, метод выбросит ``ValueError``.
- ``next()`` и ``back()`` переключают окна в порядке их объявления в ``Dialog``.
  При попытке выйти за границы списка менеджер выбросит ``ValueError``.
- ``done(result)`` закрывает текущий диалог и передаёт результат предыдущему,
  если он есть в стеке.
- ``update(data)`` добавляет или заменяет ключи в ``dialog_data`` и обновляет
  сообщение.

Режимы запуска (StartMode)
==========================

Аргумент ``mode`` у ``manager.start()`` определяет, в каком стеке открыть диалог.

.. code-block:: python

    from maxo.dialogs import LaunchMode, ShowMode, StartMode

NORMAL
------

По умолчанию менеджер открывает диалог в текущем стеке по правилам
``LaunchMode`` этого диалога. Например, поверх карточки можно открыть форму
редактирования и после закрытия формы вернуться к карточке.

.. code-block:: python

    await manager.start(ChildSG.main, mode=StartMode.NORMAL)

RESET_STACK
-----------

Менеджер удаляет все контексты текущего стека без вызова ``on_close`` и
``on_process_result``. Так можно вернуться в главное меню по команде ``/start``
из любого окна.

.. code-block:: python

    await manager.start(MainMenuSG.main, mode=StartMode.RESET_STACK)

NEW_STACK
---------

Менеджер создаёт отдельный стек и оставляет текущий без изменений.
Например, уведомление можно открыть независимо от формы, которую заполняет
пользователь.

.. code-block:: python

    await manager.start(NotificationSG.main, mode=StartMode.NEW_STACK)

Правила диалога (LaunchMode)
=============================

Задайте правило один раз при создании диалога, например
``Dialog(menu_window, launch_mode=LaunchMode.ROOT)``.

- ``STANDARD`` по умолчанию добавляет новый контекст при каждом запуске.
- ``SINGLE_TOP`` заменяет контекст, если на вершине стека уже открыт тот же
  диалог. Если сверху другой диалог, менеджер добавляет новый контекст.
- ``ROOT`` очищает выбранный стек перед запуском. Поверх такого диалога можно
  открывать другие.
- ``EXCLUSIVE`` тоже очищает стек. Пока этот диалог открыт, попытка запустить
  другой в том же стеке с ``StartMode.NORMAL`` вызовет ``ValueError``, даже
  если у нового диалога задан ``LaunchMode.ROOT``.

Обновление сообщения (ShowMode)
================================

Параметр ``show_mode`` задаёт способ обновления сообщения. По умолчанию
действует ``ShowMode.AUTO``. Чтобы вывести следующее окно в новом сообщении,
вызовите ``await manager.next(show_mode=ShowMode.SEND)`` в ``on_click``.
Диалог покажет окно, когда обработчик кнопки завершится.

В отдельном обработчике команды после ``next()``, ``back()`` или
``switch_to()`` вызовите ``await dialog_manager.show()``. Сами методы перехода
меняют состояние без отправки сообщения.

- ``AUTO`` выбирает ``SEND`` для события ``MessageCreated``
  в личном чате с ботом, если открыт стек по умолчанию. В остальных
  случаях менеджер выбирает ``EDIT``.
- ``EDIT`` обновляет предыдущее сообщение. Если его нет, бот отправляет новое.
- ``SEND`` пытается снять клавиатуру с предыдущего сообщения и отправляет новое.
- ``DELETE_AND_SEND`` пытается удалить предыдущее сообщение перед отправкой
  нового.
- ``NO_UPDATE`` позволяет сменить состояние без изменения сообщения в чате.

Стек диалогов
=============

При вызове ``done(result)`` во вложенном диалоге менеджер запускает его
обработчик ``on_close``, удаляет контекст и возвращается к предыдущему диалогу.
Чтобы принять результат, укажите ``on_process_result`` при создании
родительского диалога в ``Dialog()``. Обработчик получит начальные данные
вложенного диалога, результат и менеджер.

Пример: основной диалог и вложенный
------------------------------------

.. code-block:: python

    from maxo.dialogs import Dialog, DialogManager, StartMode, Window
    from maxo.dialogs.widgets.kbd import Button
    from maxo.dialogs.widgets.text import Const, Format
    from maxo.fsm import State, StatesGroup
    from maxo.types import MessageCallback

    class ColorSG(StatesGroup):
        pick = State()

    async def on_red(callback: MessageCallback, button: Button, manager: DialogManager):
        await manager.done(result="red")

    async def on_blue(callback: MessageCallback, button: Button, manager: DialogManager):
        await manager.done(result="blue")

    color_dialog = Dialog(
        Window(
            Const("Выберите цвет:"),
            Button(Const("🔴 Красный"), id="red", on_click=on_red),
            Button(Const("🔵 Синий"), id="blue", on_click=on_blue),
            state=ColorSG.pick,
        ),
    )

    class MainSG(StatesGroup):
        menu = State()

    async def on_pick_color(
        callback: MessageCallback,
        button: Button,
        manager: DialogManager,
    ):
        await manager.start(ColorSG.pick, mode=StartMode.NORMAL)

    async def on_color_chosen(start_data, result, manager: DialogManager):
        if result:
            manager.dialog_data["color"] = result

    async def main_getter(dialog_manager: DialogManager, **kwargs):
        color = dialog_manager.dialog_data.get("color", "не выбран")
        return {"color": color}

    main_dialog = Dialog(
        Window(
            Format("Текущий цвет: {color}"),
            Button(Const("Выбрать цвет"), id="pick", on_click=on_pick_color),
            state=MainSG.menu,
            getter=main_getter,
        ),
        on_process_result=on_color_chosen,
    )
