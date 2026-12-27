Methods
=======

Предупреждения maxo
-------------------

Все предупреждения maxo наследуют ``MaxoWarning`` из ``maxo.warnings``.

- ``MaxoDeprecationWarning`` наследует также ``DeprecationWarning``.
  Его выдаёт, например, устаревший метод ``bot.start()``.
- ``MaxoRuntimeWarning`` наследует также ``RuntimeWarning``.
  Диалог выдаёт его при неподдерживаемом типе медиа.

Чтобы временно скрыть только предупреждения об устаревших вызовах maxo,
ограничьте действие фильтра блоком ``warnings.catch_warnings()``.

.. code-block:: python

    import warnings

    from maxo.warnings import MaxoDeprecationWarning

    with warnings.catch_warnings(action="ignore", category=MaxoDeprecationWarning):
        await bot.start()

Справочник
----------

.. automodule:: maxo.bot.methods
   :members:
   :undoc-members:
