from abc import abstractmethod
from contextlib import AbstractAsyncContextManager
from enum import Enum
from typing import TYPE_CHECKING, Any, Optional, Protocol

from maxo import Bot
from maxo.dialogs.api.entities import (
    AccessSettings,
    ChatEvent,
    Context,
    Data,
    ShowMode,
    Stack,
    StartMode,
)
from maxo.enums import ChatType
from maxo.fsm import State

if TYPE_CHECKING:
    from maxo.dialogs.api.internal.widgets import Widget
    from maxo.dialogs.api.protocols.dialog import DialogProtocol
    from maxo.dialogs.context.storage import StorageProxy


class UnsetId(Enum):
    UNSET = "UNSET"


class BaseDialogManager(Protocol):
    @abstractmethod
    async def done(
        self,
        result: Any = None,
        show_mode: ShowMode | None = None,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def start(
        self,
        state: State,
        data: Data = None,
        mode: StartMode = StartMode.NORMAL,
        show_mode: ShowMode | None = None,
        access_settings: AccessSettings | None = None,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def switch_to(
        self,
        state: State,
        show_mode: ShowMode | None = None,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def update(
        self,
        data: dict[Any, Any] | None = None,
        show_mode: ShowMode | None = None,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def bg(
        self,
        user_id: int | None = None,
        chat_id: int | None = None,
        stack_id: str | None = None,
        load: bool = False,
    ) -> "BaseDialogManager":
        raise NotImplementedError

    @abstractmethod
    def fg(self) -> AbstractAsyncContextManager["DialogManager"]:
        raise NotImplementedError


class BgManagerFactory(Protocol):
    @abstractmethod
    def bg(
        self,
        bot: Bot,
        user_id: int | None,
        chat_id: int,
        stack_id: str | None = None,
        load: bool = False,
        chat_type: ChatType = ChatType.CHAT,
    ) -> "BaseDialogManager":
        raise NotImplementedError


class DialogManager(BaseDialogManager, Protocol):
    @property
    @abstractmethod
    def event(self) -> ChatEvent:
        raise NotImplementedError

    @abstractmethod
    async def mark_closed(self) -> None:
        raise NotImplementedError

    @property
    @abstractmethod
    def middleware_data(self) -> dict[Any, Any]:
        raise NotImplementedError

    @property
    @abstractmethod
    def dialog_data(self) -> dict[Any, Any]:
        raise NotImplementedError

    @property
    @abstractmethod
    def start_data(self) -> Data:
        raise NotImplementedError

    @property
    @abstractmethod
    def show_mode(self) -> ShowMode:
        raise NotImplementedError

    @show_mode.setter
    @abstractmethod
    def show_mode(self, show_mode: ShowMode) -> None:
        raise NotImplementedError

    @abstractmethod
    def is_preview(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def show(self, show_mode: ShowMode | None = None) -> None:
        raise NotImplementedError

    @abstractmethod
    async def answer_callback(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def current_context(self) -> Context:
        raise NotImplementedError

    @abstractmethod
    def has_context(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def current_stack(self) -> Stack:
        raise NotImplementedError

    @abstractmethod
    async def next(self, show_mode: ShowMode | None = None) -> None:
        raise NotImplementedError

    @abstractmethod
    async def back(self, show_mode: ShowMode | None = None) -> None:
        raise NotImplementedError

    @abstractmethod
    def find(self, widget_id: str) -> Optional["Widget"]:
        raise NotImplementedError

    @abstractmethod
    async def reset_stack(self, remove_keyboard: bool = True) -> None:
        raise NotImplementedError

    @abstractmethod
    async def load_data(self) -> dict[Any, Any]:
        raise NotImplementedError

    @abstractmethod
    async def close_manager(self) -> None:
        raise NotImplementedError

    @property
    @abstractmethod
    def disabled(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def check_disabled(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def dialog(self) -> "DialogProtocol":
        raise NotImplementedError

    @abstractmethod
    def storage(self) -> "StorageProxy":
        raise NotImplementedError

    @abstractmethod
    def is_event_simulated(self) -> bool:
        raise NotImplementedError
