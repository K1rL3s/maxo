Диспетчер и роутеры
===================

Диспетчер (Dispatcher)
----------------------

``Dispatcher`` - корневой роутер бота. Он принимает события от транспорта,
подключает :doc:`FSM <fsm>` и запускает обработчики. Простейшего бота можно
собрать прямо на диспетчере.

.. code-block:: python

    import os

    from maxo import Bot, Dispatcher
    from maxo.types import MessageCreated

    dispatcher = Dispatcher()

    @dispatcher.message_created()
    async def echo(update: MessageCreated) -> None:
        await update.answer_text(update.text or "Текста нет")

    if __name__ == "__main__":
        dispatcher.run_polling(Bot(os.environ["TOKEN"]))

Роутеры и вложенность
---------------------

Обработчики одной задачи можно собрать в ``Router``. Вложенные роутеры
подключаются через ``include()``. Например, профиль пользователя может
содержать отдельный роутер для настроек.

.. code-block:: python

    from maxo import Dispatcher, Router
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated

    dispatcher = Dispatcher()
    profile_router = Router(name="profile")
    settings_router = Router(name="settings")

    @profile_router.message_created(Command("profile"))
    async def profile(update: MessageCreated) -> None:
        await update.answer_text("Для изменения настроек введите /settings")

    @settings_router.message_created(Command("settings"))
    async def settings(update: MessageCreated) -> None:
        await update.answer_text("Уведомления включены")

    profile_router.include(settings_router)
    dispatcher.include(profile_router)

У роутера может быть только один родитель. Его можно узнать через
``parent_router``. Повторный ``include`` того же роутера вызовет
``RouterAlreadyIncludedError`` из ``maxo.errors``.

Фильтры на уровне роутера
-------------------------

Наблюдатель (observer) объединяет обработчики одного типа события в роутере.
Например, у ``message_created`` и ``message_callback`` свои фильтры.
Если общий фильтр наблюдателя не прошёл, поиск пропустит этот роутер
вместе с его дочерними роутерами и продолжится в соседних ветках.

.. code-block:: python

    from maxo import Router
    from maxo.enums import ChatType
    from maxo.routing.filters import Command, SyncFilter
    from maxo.types import MessageCreated

    group_router = Router(name="group")
    group_router.message_created.filter(
        SyncFilter(lambda event: event.message.recipient.chat_type == ChatType.CHAT),
    )

    @group_router.message_created(Command("hello"))
    async def welcome(update: MessageCreated) -> None:
        await update.answer_text("Привет, группа!")

    @group_router.message_created(Command("help"))
    async def help_handler(update: MessageCreated) -> None:
        await update.answer_text("Попробуйте /hello")

Передайте несколько фильтров в один вызов ``.filter(...)``, чтобы проверить
все условия. Следующий вызов ``.filter(...)`` заменит предыдущий набор.

Порядок обработки
-----------------

1. Диспетчер выбирает наблюдатель по типу события и проверяет общий фильтр.
2. Обработчики с подходящими :doc:`фильтрами <filters>` выполняются в порядке
   регистрации до первого обычного возврата, включая ``None``.
3. Когда подходящих обработчиков не осталось, роутер обходит дочерние ветки
   в порядке подключения через ``include()``. В каждой ветке порядок тот же.

``raise SkipHandler`` продолжает поиск со следующего обработчика текущего
наблюдателя. Если их больше нет, поиск перейдёт к дочерним роутерам.
``return UNHANDLED`` сразу передаёт поиск дочерним роутерам, пропуская
остальных обработчиков этого наблюдателя. Оба имени импортируются из
``maxo.routing.sentinels``.

Например, если добавить к диспетчеру из второго примера эхо-обработчик
без фильтров из первого, он перехватит в том числе ``/profile`` и ``/settings``.
Для ответа на остальные сообщения подключайте эхо-роутер последним.

Доступные события
-----------------

Декораторы ниже работают и на роутере, и на диспетчере.

.. list-table::
   :header-rows: 1
   :widths: 30 35 35

   * - Декоратор регистрации
     - Тип события (Update)
     - Описание
   * - ``@router.message_created()``
     - :class:`~maxo.types.message_created.MessageCreated`
     - Новое сообщение от пользователя (текст, фото, файлы и т.д.).
   * - ``@router.message_callback()``
     - :class:`~maxo.types.message_callback.MessageCallback`
     - Нажатие на кнопку Inline-клавиатуры.
   * - ``@router.message_edited()``
     - :class:`~maxo.types.message_edited.MessageEdited`
     - Пользователь отредактировал ранее отправленное сообщение.
   * - ``@router.message_removed()``
     - :class:`~maxo.types.message_removed.MessageRemoved`
     - Пользователь удалил сообщение.
   * - ``@router.comment_created()``
     - :class:`~maxo.types.comment_created.CommentCreated`
     - Пользователь или бот опубликовал комментарий.
   * - ``@router.comment_edited()``
     - :class:`~maxo.types.comment_edited.CommentEdited`
     - Пользователь или бот изменил комментарий.
   * - ``@router.comment_removed()``
     - :class:`~maxo.types.comment_removed.CommentRemoved`
     - Пользователь или бот удалил комментарий.
   * - ``@router.bot_started()``
     - :class:`~maxo.types.bot_started.BotStarted`
     - Пользователь нажал кнопку «Запустить» или впервые начал диалог с ботом.
   * - ``@router.bot_stopped()``
     - :class:`~maxo.types.bot_stopped.BotStopped`
     - Пользователь заблокировал бота.
   * - ``@router.user_added_to_chat()``
     - :class:`~maxo.types.user_added_to_chat.UserAddedToChat`
     - В групповой чат добавлен новый участник.
   * - ``@router.user_removed_from_chat()``
     - :class:`~maxo.types.user_removed_from_chat.UserRemovedFromChat`
     - Участник покинул групповой чат или был удален.
   * - ``@router.bot_added_to_chat()``
     - :class:`~maxo.types.bot_added_to_chat.BotAddedToChat`
     - Бот добавлен в групповой чат.
   * - ``@router.bot_removed_from_chat()``
     - :class:`~maxo.types.bot_removed_from_chat.BotRemovedFromChat`
     - Бот удален из группового чата.
   * - ``@router.bot_admin_permissions_changed()``
     - :class:`~maxo.types.bot_admin_permissions_changed.BotAdminPermissionsChanged`
     - Изменены права бота-администратора в групповом чате или канале.
   * - ``@router.chat_title_changed()``
     - :class:`~maxo.types.chat_title_changed.ChatTitleChanged`
     - Название группового чата изменено.
   * - ``@router.dialog_cleared()``
     - :class:`~maxo.types.dialog_cleared.DialogCleared`
     - История переписки очищена.
   * - ``@router.dialog_removed()``
     - :class:`~maxo.types.dialog_removed.DialogRemoved`
     - Диалог удален.
   * - ``@router.dialog_muted()`` / ``@router.dialog_unmuted()``
     - :class:`~maxo.types.dialog_muted.DialogMuted` / :class:`~maxo.types.dialog_unmuted.DialogUnmuted`
     - Уведомления в диалоге отключены или включены.
   * - ``@router.error()``
     - :class:`~maxo.routing.events.ErrorEvent`
     - Произошла ошибка при обработке другого события.

Сигналы жизненного цикла
~~~~~~~~~~~~~~~~~~~~~~~~

При запуске и остановке бота maxo отправляет :doc:`сигналы <signals>`.
В таблице показан порядок их вызова при штатной работе поллинга.

.. list-table::
   :header-rows: 1
   :widths: 30 35 35

   * - Декоратор регистрации
     - Тип сигнала
     - Описание
   * - ``@router.before_startup()``
     - ``BeforeStartup``
     - Перед запросом профиля бота.
   * - ``@router.after_startup()``
     - ``AfterStartup``
     - Перед первым запросом обновлений.
   * - ``@router.before_shutdown()``
     - ``BeforeShutdown``
     - После завершения обработки обновлений.
   * - ``@router.after_shutdown()``
     - ``AfterShutdown``
     - В конце остановки. При ``auto_close_bot=True`` поллер затем вызовет ``bot.close()``.

О поведении при отмене задачи см. :doc:`long-polling`.
