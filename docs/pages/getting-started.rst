Начало работы
=============

.. meta::
   :description: Как установить maxo через uv, Poetry или pip и запустить бота MAX
      на Python 3.12-3.14. Эхо-бот, обработка команд и клавиатура с кнопкой.
   :keywords: maxo установка, max.ru бот python, эхо-бот max, быстрый старт maxo, pip install maxo, uv add maxo

Установка
---------

Требования:

- Python 3.12, 3.13 или 3.14
- Токен бота с `платформы для партнёров <https://business.max.ru/self>`_

.. tab-set::

    .. tab-item:: :iconify:`material-icon-theme:uv` uv

        .. code-block:: bash

            uv add maxo

    .. tab-item:: :iconify:`devicon:poetry` Poetry

        .. code-block:: bash

            poetry add maxo

    .. tab-item:: :iconify:`devicon:pypi` pip

        .. code-block:: bash

            pip install maxo

Дополнительные зависимости:

- ``'maxo[dishka]'`` - для поддержки DI через ``dishka``
- ``'maxo[redis]'`` - для использования ``RedisStorage`` в качестве FSM-хранилища
- ``'maxo[magic_filter]'`` - для использования ``MagicFilter`` для условий срабатывания обработчиков
- ``'maxo[fastapi]'`` - для вебхуков на ``FastAPI``. Поддержка ``aiohttp`` уже входит в maxo.
- ``'maxo[preview]'`` - для PNG-диаграммы переходов диалогов. Дополнительно нужен системный Graphviz.

.. note::

  Для нескольких процессов настройте :doc:`хранилище и изоляцию FSM <event-handling/fsm>`
  в Redis. Подключение Dishka описано в :doc:`event-handling/dependency_injection`.


Быстрый старт
-------------

Задайте токен бота в переменной окружения ``TOKEN`` и сохраните код одной
вкладки в ``bot.py``. Запустите файл в том же окружении, где установили maxo.

- С uv выполните ``uv run python bot.py``.
- С Poetry выполните ``poetry run python bot.py``.
- Если устанавливали через pip, выполните ``python bot.py``.

Отправьте эхо-боту любой текст. В примерах с командой и клавиатурой отправьте
``/start``.

Больше примеров в `examples <https://github.com/K1rL3s/maxo/tree/master/examples>`_ на GitHub.

.. tab-set::

    .. tab-item:: Эхо-бот

       .. code-block:: python
          :linenos:

          import logging
          import os

          from maxo import Bot, Dispatcher
          from maxo.types import MessageCreated

          dispatcher = Dispatcher()

          @dispatcher.message_created()
          async def echo_handler(update: MessageCreated) -> None:
              await update.answer_text(update.text or "Текста нет")

          if __name__ == "__main__":
              logging.basicConfig(level=logging.INFO)
              dispatcher.run_polling(Bot(os.environ["TOKEN"]))

    .. tab-item:: Команды

       .. code-block:: python
          :linenos:

          import logging
          import os

          from maxo import Bot, Dispatcher, Router
          from maxo.routing.filters import CommandStart
          from maxo.types import MessageCreated

          router = Router()

          @router.message_created(CommandStart())
          async def start_handler(update: MessageCreated) -> None:
              await update.answer_text("Привет! Я бот")

          def main() -> None:
              logging.basicConfig(level=logging.INFO)
              dispatcher = Dispatcher()
              dispatcher.include(router)
              dispatcher.run_polling(Bot(os.environ["TOKEN"]))

          if __name__ == "__main__":
              main()

    .. tab-item:: Клавиатура

       Для фильтра по данным кнопки установите расширение в окружении бота.
       Используйте ``uv add "maxo[magic_filter]"``, ``poetry add "maxo[magic_filter]"``
       или ``pip install "maxo[magic_filter]"``.

       .. code-block:: python
          :linenos:

          import logging
          import os

          from magic_filter import F

          from maxo import Bot, Dispatcher, Router
          from maxo.integrations.magic_filter import MagicFilter
          from maxo.routing.filters import CommandStart
          from maxo.types import MessageCallback, MessageCreated
          from maxo.utils.builders import KeyboardBuilder

          router = Router()

          @router.message_created(CommandStart())
          async def start_handler(message: MessageCreated) -> None:
              keyboard = (
                  KeyboardBuilder()
                  .add_callback(
                      text="Нажми меня",
                      payload="my_callback",
                  )
                  .build()
              )
              await message.answer_text(
                  "Это сообщение с клавиатурой:",
                  keyboard=keyboard,
              )

          @router.message_callback(MagicFilter(F.payload == "my_callback"))
          async def button_handler(callback: MessageCallback) -> None:
              await callback.callback_answer("Вы нажали на кнопку!")

          def main() -> None:
              logging.basicConfig(level=logging.INFO)
              dispatcher = Dispatcher()
              dispatcher.include(router)
              dispatcher.run_polling(Bot(os.environ["TOKEN"]))

          if __name__ == "__main__":
              main()

В разделе :doc:`event-handling/facades` разобраны ответы на сообщения и
нажатия кнопок. Примеры с несколькими рядами кнопок есть в
:doc:`utils/builders`.
