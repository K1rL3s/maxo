import asyncio
from dataclasses import field
from enum import Enum
from pathlib import Path

from maxo.dialogs.api.entities import MediaAttachment, ShowMode
from maxo.dialogs.api.entities.link_preview import LinkPreviewOptions
from maxo.enums import TextFormat
from maxo.omit import Omittable, Omitted
from maxo.types import (
    Attachments,
    InlineButtons,
    InlineKeyboardAttachment,
    MaxoType,
    MediaAttachments,
    NewMessageLink,
    Recipient,
)

MarkupVariant = list[list[InlineButtons]]


class UnknownText(Enum):
    UNKNOWN = object()


class OldMessage(MaxoType):
    recipient: Recipient
    message_id: str
    sequence_id: int
    text: str | UnknownText | None
    attachments: list[Attachments]

    @property
    def keyboard(self) -> MarkupVariant | None:
        for attachment in self.attachments:
            if isinstance(attachment, InlineKeyboardAttachment):
                return attachment.payload.buttons
        return None

    @property
    def media(self) -> list[MediaAttachments]:
        return [
            attachment
            for attachment in self.attachments
            if isinstance(attachment, MediaAttachments)
        ]


class NewMessage(MaxoType):
    recipient: Recipient
    keyboard: MarkupVariant | None = None
    media: list[MediaAttachment] = field(default_factory=list)
    parse_mode: Omittable[TextFormat | None] = Omitted()
    link_preview_options: LinkPreviewOptions | None = None
    show_mode: ShowMode = ShowMode.AUTO
    text: str | None = None
    link_to: NewMessageLink | None = None
    two_step_media_edit: bool = False
    media_unchanged: bool = field(default=False, init=False, compare=False, repr=False)
    _file_mtimes: dict[Path | str, int | None] = field(
        default_factory=dict,
        init=False,
        compare=False,
        repr=False,
    )

    async def media_sources(self) -> list[str] | None:
        sources = []
        for item in self.media:
            if item.media_id:
                continue
            if item.url:
                sources.append(f"{item.type}:url:{item.url}")
            elif item.path:
                mtime = await _file_mtime_ns(item.path)
                self._file_mtimes[item.path] = mtime
                if mtime is not None:
                    sources.append(f"{item.type}:path:{mtime}:{item.path}")
        return sources if len(sources) == len(self.media) else None

    async def can_cache_media(self, media: MediaAttachment) -> bool:
        if media.media_id:
            return False
        if media.url:
            return True
        if not media.path:
            return False
        if media.path not in self._file_mtimes:
            return True
        mtime = self._file_mtimes[media.path]
        return mtime is not None and mtime == await _file_mtime_ns(media.path)

    def matches_media_types(self, media: list[MediaAttachments]) -> bool:
        return [item.type for item in self.media] == [item.type for item in media]


async def _file_mtime_ns(path: Path | str) -> int | None:
    try:
        return (await asyncio.to_thread(Path(path).stat)).st_mtime_ns
    except OSError:
        return None
