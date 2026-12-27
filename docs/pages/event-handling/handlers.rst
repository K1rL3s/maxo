Обработчики и аргументы
=======================

Обработчик получает событие, когда проходят все его фильтры. Например,
этот обработчик отвечает на команду ``/start``.

.. code-block:: python

    from maxo import Router
    from maxo.routing.filters import CommandStart
    from maxo.types import MessageCreated

    router = Router()

    @router.message_created(CommandStart())
    async def welcome(update: MessageCreated) -> None:
        await update.answer_text("Добро пожаловать!")

Декоратор регистрирует функцию на роутере. Вместо декоратора можно вызвать
``router.message_created.handler(welcome, CommandStart())``. Для работы бота
подключите роутер к диспетчеру через ``dp.include(router)``.

Аргументы
---------

Первый позиционный аргумент - само событие. Остальные аргументы maxo
берёт по имени из контекста обработки. Запрашивайте только нужные вашему
хендлеру значения.

- ``bot: Bot`` - бот, которому адресовано событие.
- ``ctx: Ctx`` - контекст события. В нём доступны данные диспетчера,
  фильтров и мидлварей.
- ``update_context: UpdateContext`` - сведения о чате и пользователе.
  Класс доступен в ``maxo.routing.middlewares.update_context``.
- ``fsm_context: FSMContext`` - :doc:`контекст FSM <fsm>`, если он создан для
  этого события.

Как передать данные из фильтра
------------------------------

Фильтр пропускает сообщения с отправителем и передаёт его в аргумент
``sender``. В хендлере повторная проверка не нужна.

.. code-block:: python

    from maxo import Ctx, Router
    from maxo.omit import is_defined
    from maxo.routing.filters import BaseFilter
    from maxo.types import MessageCreated, User

    router = Router()

    class WithSender(BaseFilter[MessageCreated]):
        async def __call__(self, update: MessageCreated, ctx: Ctx) -> bool:
            sender = update.message.sender
            if not is_defined(sender):
                return False
            ctx["sender"] = sender
            return True

    @router.message_created(WithSender())
    async def greet(update: MessageCreated, sender: User) -> None:
        await update.answer_text(f"Привет, {sender.first_name}!", format=None)

См. :doc:`dependency_injection` для передачи сервисов через
``workflow_data`` и контейнер Dishka.

Возвращаемые значения
---------------------

Обычный выход из обработчика, в том числе с ``None``, завершает поиск.
Чтобы попробовать следующий обработчик того же события, вызовите
``raise SkipHandler``. Чтобы перейти сразу к дочерним роутерам, верните
``UNHANDLED``. Оба имени доступны в ``maxo.routing.sentinels``.
Подробнее о порядке обхода см. :doc:`routers`.
