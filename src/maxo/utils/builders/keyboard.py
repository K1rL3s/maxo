from collections.abc import (
    Generator,
    Iterable,
    MutableSequence,
)
from copy import deepcopy
from itertools import chain, cycle
from typing import Self, TypeVar

from maxo._internal.limits import KeyboardValidator
from maxo.omit import Omittable, Omitted
from maxo.types import ClipboardButton, OpenAppButton
from maxo.types.buttons import InlineButtons
from maxo.types.callback_button import CallbackButton
from maxo.types.link_button import LinkButton
from maxo.types.message_button import MessageButton
from maxo.types.request_contact_button import RequestContactButton
from maxo.types.request_geo_location_button import RequestGeoLocationButton

T = TypeVar("T")


def repeat_last(items: Iterable[T]) -> Generator[T, None, None]:
    items_iter = iter(items)

    try:
        value = next(items_iter)
    except StopIteration:
        return

    yield value

    finished = False
    while True:
        if not finished:
            try:
                value = next(items_iter)
            except StopIteration:
                finished = True
        yield value


class KeyboardBuilder:
    _keyboard: MutableSequence[MutableSequence[InlineButtons]]

    __slots__ = ("_keyboard", "_validator")

    def __init__(
        self,
        keyboard: MutableSequence[MutableSequence[InlineButtons]] | None = None,
    ) -> None:
        validator = KeyboardValidator()

        if keyboard:
            validator.validate_keyboard(keyboard)
        else:
            keyboard = []

        self._keyboard = keyboard
        self._validator = validator

    def add_callback(self, text: str, payload: str) -> Self:
        return self.add(CallbackButton(text=text, payload=payload))

    def add_link(self, text: str, url: str) -> Self:
        return self.add(LinkButton(text=text, url=url))

    def add_request_contact(self, text: str) -> Self:
        return self.add(RequestContactButton(text=text))

    def add_request_geo_location(
        self,
        text: str,
        quick: Omittable[bool] = Omitted(),
    ) -> Self:
        return self.add(RequestGeoLocationButton(text=text, quick=quick))

    def add_message(self, text: str) -> Self:
        return self.add(MessageButton(text=text))

    def add_clipboard(self, text: str, payload: str) -> Self:
        return self.add(ClipboardButton(text=text, payload=payload))

    def add_open_app(
        self,
        text: str,
        contact_id: Omittable[int] = Omitted(),
        payload: Omittable[str] = Omitted(),
        *,
        web_app: str,
    ) -> Self:
        return self.add(
            OpenAppButton(
                text=text,
                contact_id=contact_id,
                payload=payload,
                web_app=web_app,
            ),
        )

    @property
    def buttons(self) -> Generator[InlineButtons, None, None]:
        yield from chain.from_iterable(deepcopy(self._keyboard))

    def build(self) -> MutableSequence[MutableSequence[InlineButtons]]:
        self._validator.validate_keyboard(self._keyboard)
        return deepcopy(self._keyboard)

    def add(self, *buttons: InlineButtons) -> Self:
        keyboard = deepcopy(self._keyboard)
        for button in buttons:
            if not keyboard or len(keyboard[-1]) >= self._validator.row_width(
                [*keyboard[-1], button],
            ):
                keyboard.append([])
            keyboard[-1].append(button)
        self._keyboard = keyboard
        return self

    def row(self, *buttons: InlineButtons, width: int | None = None) -> Self:
        if width is None:
            width = self._validator.max_width

        self._validator.validate_size(width)
        self._keyboard.extend(
            list(buttons[pos : pos + width]) for pos in range(0, len(buttons), width)
        )
        return self

    def adjust(self, *sizes: int, repeat: bool = False) -> Self:
        if not sizes:
            buttons = list(self.buttons)
            self._keyboard = []
            return self.add(*buttons)

        validated_sizes = map(self._validator.validate_size, sizes)
        sizes_iter = cycle(validated_sizes) if repeat else repeat_last(validated_sizes)
        size = next(sizes_iter)

        keyboard = []
        row: MutableSequence[InlineButtons] = []
        for button in self.buttons:
            if len(row) >= size:
                keyboard.append(row)
                size = next(sizes_iter)
                row = []
            row.append(button)
        if row:
            keyboard.append(row)

        self._keyboard = keyboard

        return self

    def attach(self, builder: "KeyboardBuilder") -> "KeyboardBuilder":
        self._keyboard.extend(builder.build())
        return self


__all__ = (
    "KeyboardBuilder",
    "KeyboardValidator",
    "repeat_last",
)
