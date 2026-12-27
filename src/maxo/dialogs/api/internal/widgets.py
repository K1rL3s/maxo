from abc import abstractmethod
from collections.abc import Awaitable, Callable
from typing import (
    Any,
    Optional,
    Protocol,
    runtime_checkable,
)

from maxo.dialogs import DialogManager
from maxo.dialogs.api.entities import MarkupVariant, MediaAttachment
from maxo.dialogs.api.entities.link_preview import LinkPreviewOptions
from maxo.dialogs.api.protocols import DialogProtocol
from maxo.types import MessageCallback, MessageCreated
from maxo.types.buttons import InlineButtons


@runtime_checkable
class Widget(Protocol):
    @abstractmethod
    def managed(self, manager: DialogManager) -> Any:
        raise NotImplementedError

    @abstractmethod
    def find(self, widget_id: str) -> Optional["Widget"]:
        raise NotImplementedError


@runtime_checkable
class TextWidget(Widget, Protocol):
    @abstractmethod
    async def render_text(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> str:
        raise NotImplementedError


@runtime_checkable
class LinkPreviewWidget(Widget, Protocol):
    @abstractmethod
    async def render_link_preview(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> LinkPreviewOptions | None:
        raise NotImplementedError


ButtonVariant = InlineButtons
RawKeyboard = list[list[ButtonVariant]]


@runtime_checkable
class KeyboardWidget(Widget, Protocol):
    @abstractmethod
    async def render_keyboard(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> RawKeyboard:
        raise NotImplementedError

    @abstractmethod
    async def process_callback(
        self,
        callback: MessageCallback,
        dialog: DialogProtocol,
        manager: DialogManager,
    ) -> bool:
        raise NotImplementedError


@runtime_checkable
class MediaWidget(Widget, Protocol):
    @abstractmethod
    async def render_media(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> list[MediaAttachment]:
        raise NotImplementedError


@runtime_checkable
class InputWidget(Widget, Protocol):
    @abstractmethod
    async def process_message(
        self,
        message: MessageCreated,
        dialog: DialogProtocol,
        manager: DialogManager,
    ) -> bool:
        raise NotImplementedError


DataGetter = Callable[..., Awaitable[dict[Any, Any]]]


@runtime_checkable
class MarkupFactory(Protocol):
    @abstractmethod
    async def render_markup(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
        keyboard: RawKeyboard,
    ) -> MarkupVariant:
        raise NotImplementedError
