Данные мини-приложения
======================

Модуль ``maxo.utils.webapp`` разбирает строку ``initData``, которую
мини-приложение передаёт на ваш сервер. Для проверки и разбора за один
вызов используйте ``safe_parse_webapp_init_data``. Передавайте исходную строку
параметров и токен бота на сервере.

.. code-block:: python

    from maxo.errors import InvalidWebAppInitDataError
    from maxo.utils.webapp import safe_parse_webapp_init_data

    def get_user_id(token: str, init_data: str) -> int | None:
        try:
            data = safe_parse_webapp_init_data(token, init_data)
        except InvalidWebAppInitDataError:
            return None
        return data.user.id

При неверной подписи или ошибке разбора полей функция вызывает
``InvalidWebAppInitDataError`` из ``maxo.errors``.
Результат разбора - объект ``WebAppInitData``. В поле ``data.user``
хранится экземпляр ``WebAppUser`` с полями ``id``,
``first_name`` и дополнительными данными профиля. ``data.chat`` может содержать
``WebAppChat`` с полями ``id`` и ``type`` или быть равным ``None``.
Значение ``start_param`` зависит от :doc:`ссылки запуска <link>`.

Проверка и разбор по отдельности
--------------------------------

- ``check_webapp_signature(token, init_data)`` возвращает ``bool`` и не
  строит модель.
- ``parse_webapp_init_data(init_data)`` строит модель без проверки подписи.
  Используйте этот вариант для уже проверенных данных.

Проверка подписи сама по себе не устанавливает срок действия данных.
Поле ``auth_date`` в модели имеет тип ``str | None``. Решение о допустимом
возрасте данных принимает приложение. При повторении параметров текущий
парсер сохраняет последнее значение. Учитывайте это, если строку читает
ещё один компонент.
