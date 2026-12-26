from abc import abstractmethod
from typing import Any, Self, cast

from maxo.dialogs.api.internal import KeyboardWidget, RawKeyboard
from maxo.dialogs.api.protocols import DialogManager, DialogProtocol
from maxo.dialogs.utils import add_exception_note
from maxo.dialogs.widgets.common import Actionable, WhenCondition, Whenable
from maxo.omit import is_defined
from maxo.types import MessageCallback


class Keyboard(Actionable, Whenable, KeyboardWidget):
    def __init__(self, id: str | None = None, when: WhenCondition = None) -> None:
        Actionable.__init__(self, id=id)
        Whenable.__init__(self, when=when)

    @add_exception_note
    async def render_keyboard(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> RawKeyboard:
        if not self.is_(data, manager):
            return []
        return await self._render_keyboard(data, manager)

    @abstractmethod
    async def _render_keyboard(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> RawKeyboard:
        raise NotImplementedError

    def callback_prefix(self) -> str | None:
        if not self.widget_id:
            return None
        return f"{self.widget_id}:"

    def _own_payload(self) -> str | None:
        return self.widget_id

    _own_callback_data = _own_payload

    def _item_payload(self, data: str | int) -> str:
        return f"{self.callback_prefix()}{data}"

    _item_callback_data = _item_payload

    async def process_callback(
        self,
        callback: MessageCallback,
        dialog: DialogProtocol,
        manager: DialogManager,
    ) -> bool:
        if callback.payload == self.widget_id:
            return await self._process_own_callback(
                callback,
                dialog,
                manager,
            )
        prefix = self.callback_prefix()
        payload = callback.payload
        if prefix and is_defined(payload) and payload.startswith(prefix):
            return await self._process_item_callback(
                callback,
                payload[len(prefix) :],
                dialog,
                manager,
            )
        return await self._process_other_callback(callback, dialog, manager)

    async def _process_own_callback(
        self,
        callback: MessageCallback,
        dialog: DialogProtocol,
        manager: DialogManager,
    ) -> bool:
        return False

    async def _process_item_callback(
        self,
        callback: MessageCallback,
        data: str,
        dialog: DialogProtocol,
        manager: DialogManager,
    ) -> bool:
        return False

    async def _process_other_callback(
        self,
        callback: MessageCallback,
        dialog: DialogProtocol,
        manager: DialogManager,
    ) -> bool:
        return False

    def __or__(self, other: "Keyboard") -> "Or":
        if isinstance(other, Or):
            return NotImplemented
        return Or(self, other)

    def __ror__(self, other: "Keyboard") -> "Or":
        return Or(other, self)


class Or(Keyboard):
    def __init__(self, *widgets: Keyboard) -> None:
        super().__init__()
        self.widgets = widgets

    async def _render_keyboard(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> RawKeyboard:
        for widget in self.widgets:
            res = await widget.render_keyboard(data, manager)
            if res and any(res):
                return res
        return []

    async def _process_other_callback(
        self,
        callback: MessageCallback,
        dialog: DialogProtocol,
        manager: DialogManager,
    ) -> bool:
        for b in self.widgets:
            if await b.process_callback(callback, dialog, manager):
                return True
        return False

    def __ior__(self, other: Keyboard) -> Self:
        self.widgets += (other,)
        return self

    def __or__(self, other: Keyboard) -> "Or":
        return Or(*self.widgets, other)

    def __ror__(self, other: Keyboard) -> "Or":
        return Or(other, *self.widgets)

    def find(self, widget_id: str) -> Keyboard | None:
        for text in self.widgets:
            if found := text.find(widget_id):
                return cast(Keyboard, found)
        return None
