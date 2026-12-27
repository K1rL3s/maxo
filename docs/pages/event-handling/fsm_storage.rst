Свои хранилища и блокировки FSM
================================

О выборе готового хранилища читайте в :doc:`руководстве по FSM <fsm>`.

Хранилище
---------

.. py:module:: maxo.fsm.storages.base

Унаследуйте хранилище от :class:`BaseStorage` и реализуйте пять асинхронных
методов. Сохраните имена и порядок параметров. ``FSMContext`` передаёт
аргументы по имени, а унаследованный ``get_value`` вызывает
``get_data(storage_key)`` с позиционным аргументом.

- ``set_state`` принимает объект ``State`` или ``None`` для сброса состояния.
  ``get_state`` возвращает имя состояния в виде строки или ``None``.
- ``set_data`` заменяет все данные по ключу. Если данных нет, ``get_data``
  возвращает пустой словарь.
- ``close`` освобождает ресурсы хранилища.

При вызове ``FSMContext.clear()`` хранилище получает сначала ``state=None``,
затем ``data={}``. Состояние и данные можно сбрасывать независимо.

Два метода уже реализованы. ``get_value`` возвращает поверхностную копию
значения по ключу или значения по умолчанию. ``update_data`` читает словарь,
обновляет его, записывает обратно и возвращает поверхностную копию результата.
Если несколько задач обновляют один ключ без общей блокировки, одна запись
может затереть другую. В этом случае реализуйте атомарное обновление в хранилище.

.. autoclass:: BaseStorage
   :members:

Блокировки
----------

Метод ``lock`` возвращает асинхронный контекстный менеджер. В протоколе
``@asynccontextmanager`` оборачивает генератор с аннотацией ``AsyncIterator[None]``.

Передайте фоновой задаче ``FSMContext`` из обработчика и тот же экземпляр
``SimpleEventIsolation``, который вы передали в ``Dispatcher(events_isolation=...)``.
Задача дождётся, пока обработчик освободит ключ, и обновит данные.

.. code-block:: python

    from maxo.fsm import FSMContext
    from maxo.fsm.storages.base import BaseEventIsolation

    async def mark_ready(context: FSMContext, isolation: BaseEventIsolation) -> None:
        async with isolation.lock(key=context.key):
            await context.update_data(ready=True)

Если обработчик уже держит блокировку ``SimpleEventIsolation``, не вызывайте
в нём ``await mark_ready(...)`` с тем же ключом. Функция будет ждать, пока
обработчик завершится. В самом обработчике достаточно вызвать
``await fsm_context.update_data(ready=True)``.

При наследовании от :class:`BaseEventIsolation` реализуйте ``lock`` и
асинхронный ``close``. Унаследованный ``aclose`` вызывает ``close``.
Если класс реализует протокол без наследования, добавьте и ``aclose``.

``Dispatcher`` не вызывает ``close()`` у хранилища и изоляции событий.
Освободите их ресурсы в приложении после завершения фоновых задач.

.. autoclass:: BaseEventIsolation
   :members:

Ключи
-----

.. py:module:: maxo.fsm.key_builder

:class:`StorageKey` хранит идентификаторы бота, чата и пользователя, а также
``destiny``. Метод ``build`` преобразует ключ в строку. Учитывайте ``type_``,
чтобы различать данные, состояние и блокировку одного пользователя.

.. autoclass:: StorageKey
   :members:

.. py:data:: DESTINY_DEFAULT
   :value: "default"

.. autoclass:: StorageKeyType
   :members:
   :exclude-members: __new__, __init__

.. autoclass:: BaseKeyBuilder
   :members:

При ``type_=None`` стандартный ``DefaultKeyBuilder`` возвращает ключ без
суффикса. Если передать тип, в конце ключа появится ``data``, ``state`` или
``lock`` после разделителя ``separator``.

.. autoclass:: DefaultKeyBuilder
   :exclude-members: __new__
   :members: __init__, build
