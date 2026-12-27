from collections.abc import Sequence
from typing import ClassVar

from maxo.enums import UploadType
from maxo.omit import is_defined
from maxo.types.attachments import Attachments, AttachmentsRequests
from maxo.types.audio_attachment import AudioAttachment
from maxo.types.audio_attachment_request import AudioAttachmentRequest
from maxo.types.buttons import InlineButtons
from maxo.types.callback_button import CallbackButton
from maxo.types.clipboard_button import ClipboardButton
from maxo.types.contact_attachment import ContactAttachment
from maxo.types.contact_attachment_request import ContactAttachmentRequest
from maxo.types.file_attachment import FileAttachment
from maxo.types.file_attachment_request import FileAttachmentRequest
from maxo.types.inline_keyboard_attachment import InlineKeyboardAttachment
from maxo.types.inline_keyboard_attachment_request import (
    InlineKeyboardAttachmentRequest,
)
from maxo.types.link_button import LinkButton
from maxo.types.open_app_button import OpenAppButton
from maxo.types.request_contact_button import RequestContactButton
from maxo.types.request_geo_location_button import RequestGeoLocationButton
from maxo.types.sticker_attachment import StickerAttachment
from maxo.types.sticker_attachment_request import StickerAttachmentRequest
from maxo.utils.upload_media import InputFile

_SHORT_ROW_BUTTONS = (
    LinkButton,
    OpenAppButton,
    RequestContactButton,
    RequestGeoLocationButton,
)
_MAX_BUTTON_TEXT = 128
_MAX_BUTTON_URL = 2048
_MAX_BUTTON_PAYLOAD = 1024
_MAX_TEXT = 4000
_MAX_ATTACHMENTS = 12
_MAX_FILE_NAME = 200
_MAX_UPLOAD_BYTES = {
    UploadType.IMAGE: 50 * 1024**2,
    UploadType.VIDEO: 250 * 1024**2,
    UploadType.AUDIO: 256 * 1024**2,
    UploadType.FILE: 4 * 1024**3,
}


class KeyboardValidator:
    max_width: ClassVar[int] = 7
    min_width: ClassVar[int] = 1
    max_buttons: ClassVar[int] = 210
    max_rows: ClassVar[int] = 30

    def validate_keyboard(self, markup: Sequence[Sequence[InlineButtons]]) -> bool:
        if sum(map(len, markup)) > self.max_buttons:
            raise ValueError(
                f"Too much buttons detected Max allowed count - {self.max_buttons}",
            )
        if not 1 <= len(markup) <= self.max_rows:
            raise ValueError(f"В клавиатуре должно быть от 1 до {self.max_rows} рядов")
        for row in markup:
            self.validate_row(row)
        return True

    def validate_row(self, row: Sequence[InlineButtons]) -> None:
        width = self.row_width(row)
        if len(row) > width:
            raise ValueError(
                f"Row of {len(row)} buttons is too long (max width: {width})",
            )
        for button in row:
            text = button.text
            if not is_defined(text) or not 1 <= len(text) <= _MAX_BUTTON_TEXT:
                raise ValueError(
                    f"В поле text кнопки нужно от 1 до {_MAX_BUTTON_TEXT} символов",
                )
            if isinstance(button, LinkButton) and len(button.url) > _MAX_BUTTON_URL:
                raise ValueError(
                    f"В поле url допустимо до {_MAX_BUTTON_URL} символов",
                )
            if (
                isinstance(button, CallbackButton | ClipboardButton)
                and len(button.payload) > _MAX_BUTTON_PAYLOAD
            ):
                raise ValueError(
                    f"В поле payload допустимо до {_MAX_BUTTON_PAYLOAD} символов",
                )

    def validate_size(self, size: int) -> int:
        if size not in range(self.min_width, self.max_width + 1):
            raise ValueError(
                f"Row size {size} is not allowed, "
                f"range: [{self.min_width}, {self.max_width}]",
            )
        return size

    def row_width(self, row: Sequence[InlineButtons]) -> int:
        if any(isinstance(button, _SHORT_ROW_BUTTONS) for button in row):
            return 3
        return self.max_width


def validate_text(text: str | None) -> None:
    if text is not None and len(text) > _MAX_TEXT:
        raise ValueError(f"Текст сообщения не должен превышать {_MAX_TEXT} символов")


def validate_attachments(
    items: Sequence[AttachmentsRequests | Attachments | InputFile],
) -> None:
    if len(items) > _MAX_ATTACHMENTS:
        raise ValueError(f"В сообщении может быть не более {_MAX_ATTACHMENTS} вложений")
    keyboards = 0
    only_with_keyboard = None
    for item in items:
        if isinstance(item, InlineKeyboardAttachmentRequest | InlineKeyboardAttachment):
            keyboards += 1
            if keyboards > 1:
                raise ValueError("Допустимо только одно вложение inline_keyboard")
            KeyboardValidator().validate_keyboard(item.payload.buttons)
        elif len(items) == 1:
            continue
        elif isinstance(item, StickerAttachmentRequest | StickerAttachment):
            raise ValueError("Вложение sticker должно быть единственным в сообщении")
        elif isinstance(item, AudioAttachmentRequest | AudioAttachment) or (
            isinstance(item, InputFile) and item.type == UploadType.AUDIO
        ):
            raise ValueError("Вложение audio должно быть единственным в сообщении")
        elif isinstance(item, ContactAttachmentRequest | ContactAttachment):
            only_with_keyboard = "contact"
        elif isinstance(item, FileAttachmentRequest | FileAttachment) or (
            isinstance(item, InputFile) and item.type == UploadType.FILE
        ):
            only_with_keyboard = "file"
    if only_with_keyboard and len(items) - keyboards > 1:
        raise ValueError(
            f"К вложению {only_with_keyboard} можно добавить только клавиатуру",
        )


def validate_upload(file: InputFile, size: int) -> None:
    if len(file.file_name) > _MAX_FILE_NAME:
        raise ValueError(f"В имени файла допустимо до {_MAX_FILE_NAME} символов")
    if size <= 0:
        raise ValueError("Нельзя загрузить пустой файл")
    limit = _MAX_UPLOAD_BYTES[file.type]
    if size > limit:
        raise ValueError(f"Размер файла {file.type} не должен превышать {limit} байт")
