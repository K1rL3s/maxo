from typing import Self

from maxo.enums.attachment_request_type import AttachmentRequestType
from maxo.omit import Omittable, Omitted
from maxo.types.attachment_request import AttachmentRequest
from maxo.types.photo_attachment_request_payload import PhotoAttachmentRequestPayload
from maxo.types.photo_token import PhotoToken


class PhotoAttachmentRequest(AttachmentRequest):
    """
    Args:
        payload:
        type:
    """

    type: AttachmentRequestType = AttachmentRequestType.IMAGE

    payload: PhotoAttachmentRequestPayload

    @classmethod
    def factory(
        cls,
        *,
        url: Omittable[str | None] = Omitted(),
        token: Omittable[str | None] = Omitted(),
        photos: Omittable[dict[str, PhotoToken] | list[str] | None] = Omitted(),
    ) -> Self:
        """
        Фабричный метод.

        Все поля являются взаимоисключающими.

        Args:
            url: Любой внешний URL изображения, которое вы хотите прикрепить. От 1 символа.
            token: Токен существующего вложения.
            photos: Словарь токенов по ID из ответа загрузки или список токенов

        """
        photos_tokens: Omittable[dict[str, PhotoToken] | list[PhotoToken] | None]
        if isinstance(photos, list):
            photos_tokens = [PhotoToken(token=photo_token) for photo_token in photos]
        else:
            photos_tokens = photos

        return cls(
            payload=PhotoAttachmentRequestPayload(
                url=url,
                token=token,
                photos=photos_tokens,
            ),
        )
