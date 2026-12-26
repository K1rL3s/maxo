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

PyMongoStorage
~~~~~~~~~~~~~~

Скачайте :download:`fsm_pymongo.py <../../../examples/fsm_pymongo.py>`.
Задайте в переменных окружения токен бота ``TOKEN`` и адрес MongoDB
``MONGODB_URI``, например ``mongodb://localhost:27017`` для локального сервера.
Установите зависимости и запустите пример из каталога, куда вы его скачали.

.. code-block:: bash

    pip install "maxo[pymongo]"
    python fsm_pymongo.py

Отправьте боту ``/city``. Когда бот спросит название города, перезапустите
его и отправьте ответ. Бот продолжит с того же шага. Повторите ``/city``,
чтобы увидеть сохранённый город.

В примере ``PyMongoStorage`` из ``maxo.fsm.storages.pymongo`` хранит состояние
и данные FSM в MongoDB. Правила формирования ключей задаёт
``DefaultKeyBuilder`` из ``maxo.fsm.key_builder``.

.. literalinclude:: ../../../examples/fsm_pymongo.py
   :language: python
   :start-at: async def main
   :end-before: if __name__

По умолчанию хранилище использует базу ``maxo_fsm`` и коллекцию ``states_and_data``.
Другие имена задайте через ``db_name`` и ``collection_name``. Параметры клиента
передайте в ``from_url()`` словарём ``connection_kwargs``.

Диспетчер не закрывает хранилище. Вызов ``await storage.close()`` закрывает
клиент, даже если вы передали свой ``AsyncMongoClient`` в ``PyMongoStorage(client)``.
Если клиент общий, перед закрытием дождитесь завершения всех задач, которые
им пользуются.

Передайте один ``DefaultKeyBuilder`` хранилищу и диспетчеру. В примере
``with_bot_id=True`` разделяет записи разных ботов, а ``with_destiny=True``
позволяет хранить стеки и контексты диалогов. Диспетчер использует эти же
правила для локальных блокировок. Для нескольких процессов отдельно настройте
общую изоляцию событий через ``events_isolation``.

Состояние и данные хранятся в двух документах. Ключ каждой записи служит
её ``_id``. Для данных используйте строковые ключи и значения, которые PyMongo
может записать в BSON. Метод ``set_data()`` заменяет словарь целиком.
``update_data()`` обновляет переданные поля верхнего уровня за одну операцию.
Если поле содержит вложенный словарь, новое значение заменит весь словарь.
Используйте запись с подтверждением, чтобы получить обновлённые данные.

``set_state(None)`` удаляет только состояние, а ``set_data({})`` - только данные.
``clear()`` выполняет эти операции по очереди.

RedisStorage
~~~~~~~~~~~~

Сохраняет состояния в Redis. Идеально для прода: данные переживают перезапуск бота, и можно запускать несколько экземпляров бота параллельно.
Требует установки ``redis`` (``pip install maxo[redis]``).

.. code-block:: python

    from maxo import Dispatcher
    from maxo.fsm.storages.redis import RedisStorage

    storage = RedisStorage.from_url("redis://localhost:6379/0")
    dispatcher = Dispatcher(storage=storage)
