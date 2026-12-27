Фасады
======

Фасад подставляет идентификатор чата, сообщения или колбэка из события.
В обработчике можно вызвать метод самого события. Диспетчер
:doc:`привяжет бота <bot-mixin>` до вызова обработчика.

Как ответить пользователю
-------------------------

.. code-block:: python

    from maxo import Router
    from maxo.types import MessageCreated

    router = Router()

    @router.message_created()
    async def echo(update: MessageCreated) -> None:
        await update.answer_text(update.text or "Текста нет")

- ``MessageCreated.answer_text`` отправляет текст и, при необходимости,
  :doc:`клавиатуру <../utils/builders>`. В ``update.text`` лежит текст из
  ``update.message.body.text``. У сообщения с вложением он может отсутствовать.
- ``MessageCreated.answer`` - другое имя ``send_message``. Этот метод принимает
  также ``media``, ``attachments`` и ``link``. Оба варианта возвращают ``Message``,
  его можно сразу редактировать через ``await sent.edit_message(...)``.
- ``reply_text`` добавляет ссылку на исходное сообщение.
- ``MessageCallback.answer`` отвечает на само нажатие, как ``callback_answer``.
  Для отдельного сообщения используйте ``answer_text``, предварительно
  проверив, что :ref:`исходное сообщение доступно <message-callback-none>`.
- В обработчике ``BotStarted`` вызывайте ``await update.send_message("Привет")``.

Если загружаете события самостоятельно, см. :ref:`bot-client-migration`.

Отправка медиа
--------------

``send_media`` принимает один файл или список. В ``send_message`` и
``edit_message`` передавайте последовательность в параметре ``media``.
Можно совместить новые файлы и токены уже загруженных вложений. Фасад
сохранит их порядок. См. :doc:`../utils/upload_media`.

Комментарии к постам
--------------------

Методы ``Bot.send_comment``, ``Bot.edit_comment``, ``Bot.delete_comment``,
``Bot.get_comment_by_id`` и ``Bot.get_comments`` работают с комментариями к
постам каналов. Объект комментария имеет тип ``CommentMessage`` и поддерживает
как привычные методы ``send_message``, ``edit_message``, ``delete_message`` и
``get_message_by_id``, так и их явные алиасы с ``comment`` в названии.

.. code-block:: python

    from maxo import Router
    from maxo.types import CommentCreated

    router = Router()

    @router.comment_created()
    async def on_comment(update: CommentCreated) -> None:
        await update.reply_text("Ответ в той же ветке")

В комментариях не поддерживаются вложения, клавиатуры, ``notify=False`` и ссылки с типом ``forward``.
Фасад игнорирует эти параметры и записывает предупреждение в лог.
Если комментарии в канале отключены, MAX API может вернуть ``500 internal.error``.

Создание, изменение и удаление комментария приходят отдельными событиями
``comment_created``, ``comment_edited`` и ``comment_removed``. В первых двух
``update.message`` автоматически загружается как ``CommentMessage``, а методы
общего фасада вызывают API комментариев.

Список доступных фасадов
------------------------

Импортируйте фасады из ``maxo.types.facades``, например
``from maxo.types.facades import ChatMethodsFacade``.

.. automodule:: maxo.types.facades.bot
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.chat
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.message
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.comment
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.callback
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.subscription
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: maxo.types.facades.attachments
   :members:
   :undoc-members:
   :show-inheritance:
