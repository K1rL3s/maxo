Methods
=======

Предупреждения maxo
-------------------

Если при обновлении приложения нужно временно скрыть предупреждения об
устаревших вызовах maxo, ограничьте действие фильтра блоком
``warnings.catch_warnings()``.

.. code-block:: python

    import warnings
    from collections.abc import Callable

    from maxo.warnings import MaxoDeprecationWarning

    def run_legacy_step(step: Callable[[], None]) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", MaxoDeprecationWarning)
            step()

Этот фильтр не затрагивает предупреждения других библиотек. Для всех
предупреждений maxo передайте в ``simplefilter`` общий класс ``MaxoWarning``
из ``maxo.warnings``. Фильтры предупреждений не влияют на записи в журнале.

- ``MaxoDeprecationWarning`` наследует ``DeprecationWarning``. Такое предупреждение
  выдаёт, например, устаревший метод ``bot.start()``.
- ``MaxoRuntimeWarning`` наследует ``RuntimeWarning``. Его можно получить,
  если передать неподдерживаемый тип медиа в диалог.

Справочник
----------

.. automodule:: maxo.bot.methods
   :members:
   :undoc-members:
