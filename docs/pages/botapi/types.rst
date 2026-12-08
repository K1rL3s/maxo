Types
=====

В ответах ``SimpleQueryResult`` и ``ModifyMembersResult`` поле ``code``
содержит код ошибки. Оно может отсутствовать или быть ``None``.
Свойство ``unsafe_code`` возвращает строку и вызывает
``AttributeIsEmptyError``, если код отсутствует или равен ``None``.

Если загрузка изображения вернула ``UploadMediaResult.photos``, передайте
словарь в ``PhotoAttachmentRequest.factory(photos=...)`` или
``AttachmentRequestBuilder.add_image(photos=...)``. Ключи словаря содержат
ID изображений, а значения - объекты ``PhotoToken``.

.. automodule:: maxo.types
   :members:
   :undoc-members:
   :show-inheritance:
