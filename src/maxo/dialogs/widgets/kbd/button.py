from collections.abc import Awaitable, Callable
from typing import Any, TypeAlias

from maxo.dialogs.api.internal import RawKeyboard, TextWidget
from maxo.dialogs.api.protocols import DialogManager, DialogProtocol
from maxo.dialogs.widgets.common import WhenCondition
from maxo.dialogs.widgets.widget_event import (
    WidgetEventProcessor,
    ensure_event_processor,
)
from maxo.omit import Omittable, Omitted, is_defined
from maxo.types import (
    CallbackButton,
    ClipboardButton,
    LinkButton,
    MessageButton,
    MessageCallback,
    OpenAppButton,
)

from .base import Keyboard

OnClick: TypeAlias = Callable[
    [MessageCallback, "Button", DialogManager],
    Awaitable[Any],
]


class Button(Keyboard):
    widget_id: str

    def __init__(
        self,
        text: TextWidget,
        id: str,
        on_click: OnClick | WidgetEventProcessor | None = None,
        when: WhenCondition = None,
    ) -> None:
        super().__init__(id=id, when=when)
        self.text = text
        self.on_click = ensure_event_processor(on_click)

    def _own_payload(self) -> str:
        """`id` обязателен для `Button`, поэтому payload всегда строка."""
        return self.widget_id

    async def _process_own_callback(
        self,
        callback: MessageCallback,
        dialog: DialogProtocol,
        manager: DialogManager,
    ) -> bool:
        await self.on_click.process_event(callback, self, manager)
        return True

    async def _render_keyboard(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> RawKeyboard:
        return [
            [
                CallbackButton(
                    text=await self.text.render_text(data, manager),
                    payload=self._own_payload(),
                ),
            ],
        ]


class Url(Keyboard):
    def __init__(
        self,
        text: TextWidget,
        url: TextWidget,
        when: WhenCondition = None,
        *,
        id: str | None = None,
    ) -> None:
        super().__init__(id=id, when=when)
        self.text = text
        self.url = url

    async def _render_keyboard(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> RawKeyboard:
        return [
            [
                LinkButton(
                    text=await self.text.render_text(data, manager),
                    url=await self.url.render_text(data, manager),
                ),
            ],
        ]


Link = Url


class WebApp(Keyboard):
    def __init__(
        self,
        text: TextWidget,
        web_app: TextWidget,
        payload: Omittable[TextWidget] = Omitted(),
        contact_id: Omittable[int] = Omitted(),
        when: WhenCondition = None,
    ) -> None:
        super().__init__(when=when)
        self.text = text
        self.web_app = web_app
        self.payload = payload
        self.contact_id = contact_id

    async def _render_keyboard(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> RawKeyboard:
        text = await self.text.render_text(data, manager)
        web_app = await self.web_app.render_text(data, manager)

        payload: Omittable[str] = Omitted()
        if is_defined(self.payload):
            payload = await self.payload.render_text(data, manager)

        return [
            [
                OpenAppButton(
                    text=text,
                    web_app=web_app,
                    payload=payload,
                    contact_id=self.contact_id,
                ),
            ],
        ]


class Clipboard(Keyboard):
    def __init__(
        self,
        text: TextWidget,
        payload: TextWidget,
        when: WhenCondition = None,
    ) -> None:
        super().__init__(when=when)
        self.text = text
        self.payload = payload

    async def _render_keyboard(
        self,
        data: dict[Any, Any],
        manager: DialogManager,
    ) -> RawKeyboard:
        return [
            [
                ClipboardButton(
                    text=await self.text.render_text(data, manager),
                    payload=await self.payload.render_text(data, manager),
                ),
            ],
        ]


class ReplyButton(Keyboard):
    def __init__(self, text: TextWidget, when: WhenCondition = None) -> None:
        super().__init__(when=when)
        self.text = text

    async def _render_keyboard(
        self,
        data: dict[object, object],
        manager: DialogManager,
    ) -> RawKeyboard:
        text = await self.text.render_text(data, manager)
        return [[MessageButton(text=text)]]
