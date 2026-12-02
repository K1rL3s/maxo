from collections.abc import Callable
from dataclasses import dataclass
from inspect import Parameter, signature
from typing import Any

import pytest

from maxo.errors import AttributeIsEmptyError
from maxo.types import (
    BotAddedToChat,
    CommentCreated,
    MessageCallback,
    MessageCreated,
    base,
)
from maxo.types.base import FacadeMaxoType, MaxoType


@pytest.mark.parametrize(
    ("model", "field_name"),
    [
        (BotAddedToChat, "chat_id"),
        (CommentCreated, "message"),
        (MessageCallback, "callback"),
        (MessageCreated, "message"),
    ],
)
def test_model_field_with_facade_stays_required(
    model: type[MaxoType],
    field_name: str,
) -> None:
    assert signature(model).parameters[field_name].default is Parameter.empty


def test_default_can_come_from_mixin() -> None:
    class Mixin:
        count = 1

    class Host(MaxoType, Mixin):
        count: int

    assert signature(Host).parameters["count"].default == 1


def test_explicit_default_overrides_mixin_attribute() -> None:
    class Mixin:
        count = 1

    class Host(MaxoType, Mixin):
        count: int = 2

    assert Host().count == 2


class _Greeter(MaxoType):
    def greet(self) -> str:
        return "base"


class _Slotted(_Greeter):
    x: int = 1

    def greet(self) -> str:
        return "slotted+" + super().greet()


class _NotSlotted(_Slotted, slots=False):
    def greet(self) -> str:
        return "plain+" + super().greet()


class _OwnSlots(_Greeter):
    __slots__ = ("x",)

    def greet(self) -> str:
        return "own+" + super().greet()


def test_slots_flag() -> None:
    assert not hasattr(_Slotted(), "__dict__")
    assert hasattr(_NotSlotted(), "__dict__")


@pytest.mark.parametrize(
    ("class_", "greeting"),
    [
        (_Slotted, "slotted+base"),
        (_NotSlotted, "plain+slotted+base"),
        (_OwnSlots, "own+base"),
    ],
)
def test_zero_arg_super(class_: type[_Greeter], greeting: str) -> None:
    assert class_().greet() == greeting


def test_class_cell_is_filled_before_dataclass(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # В Python 3.14.0-3.14.4 dataclass падает на пустой ячейке __class__.
    # Проверяем саму ячейку, чтобы тест ловил регрессию и в новых версиях.
    wrapped: list[type] = []

    def spy(**kwargs: Any) -> Callable[[type], type]:  # Any: параметры dataclass
        def wrap(class_: type) -> type:
            greet = vars(class_)["greet"]
            cell = greet.__closure__[greet.__code__.co_freevars.index("__class__")]
            assert cell.cell_contents is class_
            wrapped.append(class_)
            return dataclass(**kwargs)(class_)

        return wrap

    monkeypatch.setattr(base, "dataclass", spy)

    class Child(_Greeter):
        def greet(self) -> str:
            return "child+" + super().greet()

    assert wrapped
    assert Child().greet() == "child+base"


def test_unbound_facade_error_can_be_formatted() -> None:
    with pytest.raises(AttributeIsEmptyError) as error:
        _ = FacadeMaxoType().bot

    assert str(error.value) == "FacadeMaxoType._bot is empty (None)"
