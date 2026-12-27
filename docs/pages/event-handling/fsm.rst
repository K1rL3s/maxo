Состояния (FSM)
===============

Конечный автомат (Finite State Machine, FSM) - это механизм, позволяющий боту «помнить», на каком этапе диалога находится конкретный пользователь, и сохранять связанные с этим данные.

Без FSM бот реагирует на каждое сообщение изолированно. С FSM вы можете создавать сценарии: опросы, меню, пошаговые формы.

Определение состояний
---------------------

Состояния группируются в классы, наследуемые от ``StatesGroup``. Каждое состояние - экземпляр класса ``State``.

.. code-block:: python

    from maxo.fsm import State, StatesGroup

    class Registration(StatesGroup):
        waiting_name = State()
        waiting_age = State()
        waiting_bio = State()

Переходы между состояниями
--------------------------

Чтобы переключить пользователя в другое состояние, используется объект ``FSMContext``, который автоматически передается в обработчик, если указать аргумент ``fsm_context``.

.. code-block:: python

    from maxo.fsm import FSMContext
    from maxo.routing.ctx import Ctx
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated

    # Импортируйте вашу группу состояний
    # from states import Registration

    @router.message_created(Command("register"))
    async def start_registration(
        update: MessageCreated,
        ctx: Ctx,
        fsm_context: FSMContext,
    ):
        await update.answer_text("Как вас зовут?")
        # Устанавливаем состояние "ожидание имени"
        await fsm_context.set_state(Registration.waiting_name)

Фильтрация по состоянию
-----------------------

Чтобы обработчик сработал только в определенном состоянии, используйте ``StateFilter``.

.. code-block:: python

    from maxo.fsm import FSMContext, StateFilter
    from maxo.routing.ctx import Ctx
    from maxo.types import MessageCreated

    # Этот хендлер сработает только если пользователь находится в состоянии waiting_name
    @router.message_created(StateFilter(Registration.waiting_name))
    async def process_name(
        update: MessageCreated,
        ctx: Ctx,
        fsm_context: FSMContext,
    ):
        name = update.message.body.text

        # Сохраняем данные в память FSM
        await fsm_context.update_data(name=name)

        await update.answer_text(f"Приятно познакомиться, {name}! Сколько вам лет?")
        # Переходим к следующему шагу
        await fsm_context.set_state(Registration.waiting_age)


Работа с данными
----------------

``FSMContext`` позволяет не только переключать состояния, но и хранить данные, специфичные для текущего пользователя и диалога.

- ``await fsm_context.update_data(key=value)`` - добавить или обновить данные.
- ``await fsm_context.get_data()`` - получить все сохраненные данные (словарь).
- ``await fsm_context.get_value("key")`` - получить конкретное значение.
- ``await fsm_context.clear()`` - сбросить состояние и очистить все данные (завершить диалог).

.. code-block:: python

    from maxo.fsm import FSMContext, StateFilter
    from maxo.routing.ctx import Ctx
    from maxo.types import MessageCreated

    @router.message_created(StateFilter(Registration.waiting_age))
    async def process_age(
        update: MessageCreated,
        ctx: Ctx,
        fsm_context: FSMContext,
    ):
        age = update.message.body.text

        # Получаем сохраненные ранее данные
        data = await fsm_context.get_data()
        name = data.get("name")

        await update.answer_text(f"Анкета:\nИмя: {name}\nВозраст: {age}")

        # Завершаем диалог
        await fsm_context.clear()

Контекст FSM вне обработчика
----------------------------

В фоновой задаче используйте тот же диспетчер, который получает события.
При ``Dispatcher(disable_fsm=True)`` значение ``dp.fsm`` равно ``None``.

- ``await dp.fsm.resolve_context(bot, chat_id, user_id)`` выбирает ключ по
  стратегии диспетчера, как и обработчик. Если нужного ID нет, метод вернёт
  ``None``. Например, для ``FSMStrategy.CHAT`` достаточно передать
  ``chat_id`` и указать ``user_id=None``.
- ``await dp.fsm.get_context(bot, chat_id, user_id)`` использует оба ID
  без изменений при любой стратегии.

Даже если у пользователя нет активного шага, по ключу вы получите
``FSMContext``. В этом случае ``await state.get_state()`` вернёт ``None``.

Допустим, обработчик сохраняет уникальный номер каждой новой анкеты через
``await fsm_context.update_data(form_id=form_id)``. Когда срок заполнения
истечёт, фоновая задача сверит номер, чтобы не удалить новую анкету.

.. code-block:: python

    from maxo import Bot, Dispatcher
    from maxo.fsm.storages.memory import SimpleEventIsolation

    isolation = SimpleEventIsolation()
    dp = Dispatcher(events_isolation=isolation)


    async def expire_form(bot: Bot, chat_id: int, user_id: int, form_id: int) -> None:
        if dp.fsm is None:
            return

        state = await dp.fsm.resolve_context(bot, chat_id, user_id)
        if state is None:
            return

        async with isolation.lock(key=state.key):
            if await state.get_value("form_id") == form_id:
                await state.clear()

Вне обработчика контекст сам не захватывает блокировку. Задача и диспетчер
используют один экземпляр ``SimpleEventIsolation``, чтобы обработчик в том же
процессе не успел изменить анкету между проверкой и очисткой.

Для создания контекста оба метода получают ID бота через ``await bot.me()``.
Первый вызов может отправить запрос ``GET /me``. Если несколько ботов используют
общее хранилище, включите ``with_bot_id=True`` у ``DefaultKeyBuilder``. Иначе
при совпадении ``chat_id``, ``user_id`` и ``destiny`` один бот может
изменить состояние и данные другого.

По умолчанию оба метода используют ``destiny="default"``. Для других значений
передайте хранилищу и механизму блокировок ``DefaultKeyBuilder(with_destiny=True)``
из ``maxo.fsm.key_builder``.

Хранилища
--------------------

Данные FSM должны где-то храниться. **maxo** поддерживает несколько хранилищ.

MemoryStorage
~~~~~~~~~~~~~

Используется по умолчанию, если вы не указали иное при создании ``Dispatcher``. Хранит данные в оперативной памяти (RAM).
**Внимание:** при перезапуске бота все состояния сбрасываются. Подходит для разработки.

.. code-block:: python

    from maxo import Dispatcher
    from maxo.fsm.storages.memory import MemoryStorage

    dispatcher = Dispatcher(storage=MemoryStorage())

RedisStorage
~~~~~~~~~~~~

Сохраняет состояния в Redis. Идеально для прода: данные переживают перезапуск бота, и можно запускать несколько экземпляров бота параллельно.
Требует установки ``redis`` (``pip install maxo[redis]``).

.. code-block:: python

    from maxo import Dispatcher
    from maxo.fsm.storages.redis import RedisStorage

    storage = RedisStorage.from_url("redis://localhost:6379/0")
    dispatcher = Dispatcher(storage=storage)

Стратегии FSM
-------------

По умолчанию у каждого пользователя своя анкета в каждом чате. Для общей
викторины выберите ``FSMStrategy.CHAT``. Тогда один участник сможет продолжить
игру с вопроса, на котором остановился другой.

.. code-block:: python

    from maxo import Dispatcher
    from maxo.fsm import FSMStrategy

    dispatcher = Dispatcher(fsm_strategy=FSMStrategy.CHAT)

Для событий с одинаковым ключом ``StorageKey`` бот использует одно состояние,
общие данные и блокировку. Стратегия задаёт поля ``chat_id`` и ``user_id`` ключа.
В ``update_context`` остаются исходные ID.

.. list-table::
   :header-rows: 1

   * - Стратегия
     - Для кого хранится состояние
     - Пара в ``StorageKey``
   * - ``USER_IN_CHAT`` (по умолчанию)
     - Для пользователя в конкретном чате
     - ``(chat_id, user_id)``
   * - ``CHAT``
     - Для всех участников чата
     - ``(chat_id, chat_id)``
   * - ``GLOBAL_USER``
     - Для пользователя во всех чатах
     - ``(user_id, user_id)``

Для ``USER_IN_CHAT`` нужны оба ID. Для события ``BotAddedToChat`` без пользователя
подходит только ``CHAT``, а для ``MessageCallback`` без сообщения - только
``GLOBAL_USER``. Значение ``0`` считается допустимым ID.

Если у события нет нужного ID (``None``) или неизвестен бот, мидлварь
пропускает блокировку и не добавляет в ``ctx`` поля ``state``, ``fsm_context``
и ``raw_state``. Хранилище ``fsm_storage`` остаётся доступным.

При смене стратегии maxo не переносит состояние и данные. Ключи разных
стратегий могут совпасть. Если вы используете несколько стратегий в одной
базе Redis, задайте каждой свой ``prefix`` в ``DefaultKeyBuilder`` для хранилища
и блокировок. Чтобы разделить данные нескольких ботов, включите
``with_bot_id=True``.
