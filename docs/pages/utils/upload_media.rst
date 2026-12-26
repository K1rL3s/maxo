Отправка и скачивание файлов
============================

Чтобы отправить файл из обработчика, вызовите ``update.send_media``. Фасад
получит у MAX адрес для загрузки, передаст файл и отправит сообщение с вложением.

Файл на диске или в памяти
--------------------------

В ``maxo.utils.upload_media`` есть две реализации ``InputFile``.
``FSInputFile`` читает файл по пути, ``BufferedInputFile`` принимает готовые
байты и имя файла. В обоих случаях выберите фабрику по типу вложения -
``image``, ``video``, ``audio`` или ``file``.

.. code-block:: python

    from pathlib import Path

    from maxo import Router
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated
    from maxo.utils.upload_media import BufferedInputFile, FSInputFile

    router = Router()

    @router.message_created(Command("photo"))
    async def photo(update: MessageCreated) -> None:
        await update.send_media(FSInputFile.image(Path("photo.jpg")), text="Фото")

    @router.message_created(Command("report"))
    async def report(update: MessageCreated) -> None:
        data = "Заказ готов".encode()
        await update.send_media(BufferedInputFile.file(data, "report.txt"))

Для команды ``/photo`` поместите ``photo.jpg`` в каталог, из которого запускаете
бота. При попытке загрузить пустой файл фасад выбросит ``ValueError``.

Повторная отправка
------------------

Если у вас есть токен вложения, используйте его повторно. Например,
можно загрузить новую фотографию и отправить её вместе с уже загруженным
видео. Порядок вложений в сообщении совпадёт с порядком в списке ``media``.
В методах ``send_message`` и ``edit_message`` передавайте в ``media`` список
даже для одного файла.

.. code-block:: python

    from maxo.types import MessageCreated, VideoAttachmentRequest
    from maxo.utils.upload_media import BufferedInputFile

    async def send_album(
        update: MessageCreated, photo: bytes, video_token: str
    ) -> None:
        await update.send_message(
            text="Фото и видео",
            media=[
                BufferedInputFile.image(photo, "photo.jpg"),
                VideoAttachmentRequest.factory(token=video_token),
            ],
        )

Для отдельной загрузки вызовите ``await update.upload_media(file)``.
Фасад вернёт пару ``(UploadType, token)``. Низкоуровневый метод
``bot.upload_media`` принимает уже полученный ``upload_url`` и объект
``unihttp.http.UploadFile``.

Как выбрать способ загрузки
---------------------------

Настройки ``UploadConfig`` применяются к загрузкам через фасады бота.

.. code-block:: python

    import os

    from maxo import Bot
    from maxo.bot import UploadConfig, UploadMethod

    config = UploadConfig(method=UploadMethod.AUTO, not_ready_max_retries=30)
    bot = Bot(os.environ["TOKEN"], upload_config=config)

- ``AUTO`` выбирает загрузку частями, если размер файла достиг
  ``resumable_threshold`` (по умолчанию 50 МиБ).
- ``SINGLE`` читает файл целиком и отправляет одним multipart-запросом.
- ``RESUMABLE`` отправляет части последовательно. ``FSInputFile`` в этом
  режиме читает с диска по ``chunk_size`` байт. Параметр ``chunk_retries``
  задаёт число повторных попыток для каждой части.

``not_ready_max_retries`` задаёт число повторов отправки при ответе
``attachment.not.ready``, когда MAX ещё обрабатывает вложение.
Параметры HTTP-клиента для разных способов загрузки описаны в :doc:`../botapi/bot`.

Свой источник данных
--------------------

В подклассе ``InputFile`` реализуйте свойства ``file_name`` и ``type``
(``UploadType`` из ``maxo.enums``) и асинхронный метод ``read()``, который
возвращает содержимое файла в виде ``bytes``.

Для больших файлов переопределите ещё два метода.
Асинхронный метод ``size()`` возвращает размер файла в байтах.
Асинхронный генератор ``stream(chunk_size)`` выдаёт порции данных типа ``bytes``
размером до ``chunk_size`` байт.

Если оставить базовые реализации, фасад дважды прочитает весь файл в память.
Первый раз ``size()`` вызовет ``read()``, чтобы узнать размер. Для отправки
в режиме ``SINGLE`` фасад снова вызовет ``read()`` напрямую, а в режиме
``RESUMABLE`` это сделает ``stream()``.

Как скачать вложение
--------------------

``bot.download`` принимает URL или экземпляр ``AttachmentPayload``.
Для документа передайте ``file.payload``, для фотографии - ``photo.payload.url``.

.. code-block:: python

    from pathlib import Path

    from maxo.types import MessageCreated

    async def save_document(update: MessageCreated, path: Path) -> None:
        document = update.message.body.file
        if document is not None:
            await update.bot.download(document.payload, destination=path)

С путём в ``destination`` метод пишет в файл и возвращает ``None``.
Без ``destination`` результатом будет ``BytesIO``. Если передать открытый
двоичный поток, метод вернёт его же. По умолчанию позиция потока после
записи сбрасывается в начало. Отключить перемотку можно через ``seek=False``.
