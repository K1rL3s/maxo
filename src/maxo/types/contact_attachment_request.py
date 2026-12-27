from typing import Self

from maxo.enums.attachment_request_type import AttachmentRequestType
from maxo.omit import Omittable, Omitted
from maxo.types.attachment_request import AttachmentRequest
from maxo.types.contact_attachment_request_payload import (
    ContactAttachmentRequestPayload,
)


class ContactAttachmentRequest(AttachmentRequest):
    """
    Запрос на прикрепление карточки контакта к сообщению. К сообщению можно прикрепить один контакт. Совместно с ним можно прикрепить дополнительно одно вложение с кнопкой (`type: inline_keyboard`). Передача других типов вложений совместно с контактом не поддерживается

    Args:
        payload: Данные для прикрепления карточки контакта к сообщению. К сообщению можно прикрепить один контакт. Совместно с ним можно прикрепить дополнительно одно вложение с кнопкой (`type: inline_keyboard`). Передача других типов вложений совместно с контактом не поддерживается
        type:
    """

    type: AttachmentRequestType = AttachmentRequestType.CONTACT

    payload: ContactAttachmentRequestPayload
    """Данные для прикрепления карточки контакта к сообщению. К сообщению можно прикрепить один контакт. Совместно с ним можно прикрепить дополнительно одно вложение с кнопкой (`type: inline_keyboard`). Передача других типов вложений совместно с контактом не поддерживается"""

    @classmethod
    def factory(
        cls,
        name: str | None = None,
        contact_id: Omittable[int | None] = Omitted(),
        vcf_info: Omittable[str | None] = Omitted(),
        vcf_phone: Omittable[str | None] = Omitted(),
    ) -> Self:
        """
        Для отправки контакта передайте contact_id или карточку VCF в vcf_info.
        Одного номера телефона в vcf_phone недостаточно.

        Args:
            name: Имя контакта.
            contact_id: ID контакта в MAX.
            vcf_info: Полная информация о контакте в формате VCF.
            vcf_phone: Номер телефона. Поле сохранено для совместимости

        """
        return cls(
            payload=ContactAttachmentRequestPayload(
                name=name,
                contact_id=contact_id,
                vcf_info=vcf_info,
                vcf_phone=vcf_phone,
            ),
        )
