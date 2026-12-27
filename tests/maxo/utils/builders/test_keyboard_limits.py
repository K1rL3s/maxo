from collections.abc import MutableSequence

import pytest

from maxo.types import (
    CallbackButton,
    ClipboardButton,
    LinkButton,
    MessageButton,
    OpenAppButton,
    RequestContactButton,
    RequestGeoLocationButton,
)
from maxo.types.buttons import InlineButtons
from maxo.utils.builders import AttachmentRequestBuilder, KeyboardBuilder


def test_keyboard_limits_apply_to_the_final_layout() -> None:
    button = MessageButton(text="Да")
    builder = KeyboardBuilder().add(*([button] * 210))

    assert [len(row) for row in builder.build()] == [7] * 30
    with pytest.raises(ValueError, match="210"):
        builder.add(button).build()

    builder = KeyboardBuilder().add(*([button] * 31)).adjust(1)
    with pytest.raises(ValueError, match="30"):
        builder.build()
    assert len(builder.adjust(2).build()) == 16


def test_row_limit_after_attaching_or_mutating_keyboard() -> None:
    markup: MutableSequence[MutableSequence[InlineButtons]] = [
        [MessageButton(text="Да")] for _ in range(30)
    ]
    builder = KeyboardBuilder(markup)
    markup[0][0].text = ""
    with pytest.raises(ValueError, match="text"):
        builder.build()
    markup[0][0].text = "Да"
    with pytest.raises(ValueError, match="30"):
        KeyboardBuilder([*markup, [MessageButton(text="Нет")]])
    with pytest.raises(ValueError, match="30"):
        builder.attach(KeyboardBuilder().add_message("Нет")).build()


@pytest.mark.parametrize(
    "restricted",
    [
        LinkButton(text="Сайт", url="https://example.org"),
        OpenAppButton(text="Приложение", web_app="app"),
        RequestContactButton(text="Контакт"),
        RequestGeoLocationButton(text="Адрес"),
    ],
)
def test_add_wraps_mixed_rows_and_adjust_checks_width(
    restricted: InlineButtons,
) -> None:
    button = MessageButton(text="Да")
    builder = KeyboardBuilder().add(button, restricted, button, button)
    assert builder.build() == [[button, restricted, button], [button]]
    with pytest.raises(ValueError, match="max width: 3"):
        builder.adjust(4).build()
    assert builder.adjust().build() == [[button, restricted, button], [button]]

    builder = KeyboardBuilder().add(button, button, button).add(restricted)
    assert builder.build() == [[button, button, button], [restricted]]


def test_row_validates_chunks_instead_of_entire_input() -> None:
    link = LinkButton(text="Сайт", url="https://example.org")
    builder = KeyboardBuilder().row(*([link] * 9), width=3)
    assert builder.build() == [[link] * 3] * 3
    with pytest.raises(ValueError, match="max width: 3"):
        builder.row(*([link] * 4), width=4).build()


@pytest.mark.parametrize(
    ("button", "limit"),
    [
        (MessageButton(), "text"),
        (MessageButton(text=""), "text"),
        (MessageButton(text="я" * 129), "128"),
        (LinkButton(text="Сайт", url="x" * 2049), "2048"),
        (CallbackButton(text="Да", payload="я" * 1025), "1024"),
        (ClipboardButton(text="Текст", payload="я" * 1025), "1024"),
    ],
)
def test_invalid_button_fields(button: InlineButtons, limit: str) -> None:
    with pytest.raises(ValueError, match=limit):
        KeyboardBuilder().add(button).build()


def test_unicode_limits_and_open_app_payload() -> None:
    buttons = (
        KeyboardBuilder()
        .add_callback("я" * 128, "я" * 1024)
        .add_clipboard("Текст", "я" * 1024)
        .add_link("Сайт", "x" * 2048)
        .add_open_app("Открыть", payload="я" * 1025, web_app="app")
        .build()
    )
    assert [len(row) for row in buttons] == [3, 1]


def test_attachment_builder_checks_raw_and_modified_buttons() -> None:
    link = LinkButton(text="Сайт", url="https://example.org")
    with pytest.raises(ValueError, match="max width: 3"):
        AttachmentRequestBuilder().add_inline_keyboard([[link] * 4])
    builder = AttachmentRequestBuilder().add_inline_keyboard([[link]])
    link.text = ""
    with pytest.raises(ValueError, match="text"):
        builder.build()


def test_add_only_changes_the_last_of_repeated_rows() -> None:
    button = MessageButton(text="Да")
    link = LinkButton(text="Сайт", url="https://example.org")
    builder = KeyboardBuilder([[button]] * 2).add(link)

    assert builder.build() == [[button], [button, link]]
