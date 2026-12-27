Состояния (FSM)
===============

Конечный автомат (Finite State Machine, FSM) хранит шаг диалога и данные
пользователя между сообщениями. Например, команда ``/register`` запускает
анкету. Сначала бот ждёт имя, затем город. После заполнения он удаляет
состояние и ответы.

Анкета в два шага
-----------------

.. code-block:: python

    import os

    from maxo import Bot, Dispatcher
    from maxo.fsm import FSMContext, State, StateFilter, StatesGroup
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated

    class Registration(StatesGroup):
        name = State()
        city = State()

    dp = Dispatcher()

    @dp.message_created(Command("register"))
    async def start(update: MessageCreated, state: FSMContext | None = None) -> None:
        if state is None:
            return
        await state.clear()
        await state.set_state(Registration.name)
        await update.answer_text("Как вас зовут?")

    @dp.message_created(StateFilter(Registration.name))
    async def name(update: MessageCreated, state: FSMContext) -> None:
        if not update.text:
            await update.answer_text("Напишите имя текстом")
            return
        await state.update_data(name=update.text)
        await state.set_state(Registration.city)
        await update.answer_text("В каком городе вы живёте?")

    @dp.message_created(StateFilter(Registration.city))
    async def city(update: MessageCreated, state: FSMContext) -> None:
        if not update.text:
            await update.answer_text("Напишите город текстом")
            return
        name = await state.get_value("name")
        await update.answer_text(f"{name}, город {update.text}", format=None)
        await state.clear()

    if __name__ == "__main__":
        dp.run_polling(Bot(os.environ["TOKEN"]))

Команда зарегистрирована первой, поэтому повторная отправка ``/register``
перезапускает анкету на любом шаге.

Откуда берётся контекст
-----------------------

По умолчанию диспетчер добавляет в ``ctx`` хранилище ``fsm_storage``. Если
известны бот, ``chat_id`` и ``user_id``, мидлварь получает блокировку по ключу
и создаёт ``FSMContext``. Без отправителя, например у поста канала, такого
контекста может не быть. Поэтому у первого обработчика есть значение по
умолчанию для ``state``.

Имена ``state`` и ``fsm_context`` указывают на один объект. ``raw_state``
содержит имя состояния на момент входа в обработку или ``None``.
Для чтения после перехода используйте ``await state.get_state()``.

- ``set_state(step)`` меняет шаг, ``set_state(None)`` сбрасывает только шаг.
- ``update_data(name=value)`` дополняет словарь, ``set_data(data)`` заменяет его.
- ``get_data()`` читает весь словарь, ``get_value("name")`` - одно значение.
- ``clear()`` очищает и шаг, и данные.

Все эти методы асинхронные. ``Dispatcher(disable_fsm=True)`` отключает
мидлварь целиком, включая добавление хранилища и изоляцию событий.

Хранилище и изоляция событий
-----------------------------

``Dispatcher()`` создаёт ``MemoryStorage`` и ``SimpleEventIsolation`` из
``maxo.fsm.storages.memory``. Данные живут в памяти процесса. События с
одинаковым ключом обрабатываются последовательно под ``asyncio.Lock``.
При перезапуске данные пропадут. Если нужно оставить FSM без блокировок,
передайте ``events_isolation=DisabledEventIsolation()`` из того же модуля.

Для работы с Redis в нескольких процессах выполните ``pip install "maxo[redis]"``.
Настройте и хранилище, и блокировки. Если передать только ``storage``,
диспетчер по-прежнему будет блокировать обработку лишь в своём процессе.

.. code-block:: python

    from redis.asyncio import Redis

    from maxo import Bot, Dispatcher, Router
    from maxo.fsm.key_builder import DefaultKeyBuilder
    from maxo.fsm.storages.redis import RedisStorage

    async def run(bot: Bot, router: Router, redis_url: str) -> None:
        keys = DefaultKeyBuilder(with_bot_id=True, with_destiny=True)
        async with Redis.from_url(redis_url) as redis:
            storage = RedisStorage(
                redis=redis,
                key_builder=keys,
                state_ttl=3600,
                data_ttl=3600,
            )
            isolation = storage.create_isolation()
            dp = Dispatcher(storage=storage, events_isolation=isolation)
            dp.include(router)
            await dp.start_polling(bot)

Функция ``Redis.from_url`` принимает URL вида ``redis://localhost:6379/0``.
При выходе из ``async with`` клиент закроет свой пул соединений,
даже если запуск бота завершится ошибкой.
У ``RedisStorage.from_url`` пул создаётся отдельно от клиента, поэтому
вызов ``await storage.close()`` оставляет пул открытым.

``state_ttl`` и ``data_ttl`` задают независимые сроки хранения с момента
записи шага и данных. В примере оба равны часу. По умолчанию оба
параметра равны ``None``. RedisStorage сохраняет данные через JSON.

``storage.create_isolation()`` создаёт ``RedisEventIsolation`` с тем же
клиентом Redis и правилами формирования ключей. По умолчанию срок действия
блокировки - 60 секунд. Его можно изменить через ``lock_kwargs={"timeout": 90}``.
Подберите значение с запасом на выполнение обработчика. Общая изоляция не
снимает :doc:`ограничения Long Polling <long-polling>` на число подключений.

Ключи хранения
--------------

``StorageKey`` содержит ``bot_id``, ``chat_id``, ``user_id`` и ``destiny``.
У обычной FSM ``destiny`` равно ``DESTINY_DEFAULT`` (``"default"``).
``DefaultKeyBuilder`` собирает строку из префикса, идентификаторов и типа
записи ``StorageKeyType`` (``state``, ``data`` или ``lock``).

.. code-block:: python

    from maxo.fsm.key_builder import DefaultKeyBuilder, StorageKey, StorageKeyType

    key = StorageKey(bot_id=10, chat_id=20, user_id=30)
    assert DefaultKeyBuilder().build(key, StorageKeyType.STATE) == "fsm:20:30:state"

    keys = DefaultKeyBuilder(with_bot_id=True, with_destiny=True)
    assert keys.build(key, StorageKeyType.LOCK) == "fsm:20:30:10:default:lock"

Включите ``with_bot_id=True``, если одно хранилище используют несколько
ботов. Для :doc:`диалогов <../dialogs/quickstart>` укажите ``with_destiny=True``
даже при одном стеке. Менеджер хранит стек и контекст диалога под разными
ключами с собственными значениями ``destiny``. Без этой настройки
``DefaultKeyBuilder`` вызовет ``ValueError``.

``Dispatcher(key_builder=keys)`` передаёт правила только хранилищу и изоляции,
которые создаёт сам. Для явно переданного хранилища укажите ``key_builder``
в его конструкторе. У диалогов отдельная блокировка стека. В примере с Redis
после подключения диалогов к роутеру и до запуска поллинга вызовите
``setup_dialogs(dp, events_isolation=isolation)`` из ``maxo.dialogs``.
По умолчанию ``setup_dialogs`` создаёт свою локальную изоляцию с
``with_destiny=True``.

Свои реализации
---------------

Для нового хранилища реализуйте асинхронные операции ``BaseStorage`` для
чтения и записи состояния и словаря, а также ``close()``.
Для своей изоляции реализуйте ``BaseEventIsolation.lock(key)`` как
асинхронный контекстный менеджер и предоставьте метод ``close()``.
Оба интерфейса доступны в ``maxo.fsm.storages.base``. Правила преобразования
ключа задаёт ``BaseKeyBuilder.build(key, type_)`` из ``maxo.fsm.key_builder``.
