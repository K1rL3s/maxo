import pytest

from maxo.dialogs import DialogManager
from maxo.dialogs.api.exceptions import InvalidWidgetIdError
from maxo.dialogs.widgets.kbd import ListGroup, Url
from maxo.dialogs.widgets.text import Const
from maxo.types import LinkButton


async def test_render_url(mock_manager: DialogManager) -> None:
    url = Url(
        Const("Github"),
        Const("https://github.com/Tishka17/aiogram_dialog/"),
    )

    keyboard = await url.render_keyboard(data={}, manager=mock_manager)

    button = keyboard[0][0]
    assert isinstance(button, LinkButton)
    assert button.text == "Github"
    assert button.url == "https://github.com/Tishka17/aiogram_dialog/"


async def test_named_url_preserves_positional_when(mock_manager: DialogManager) -> None:
    url = Url(Const("Open"), Const("https://example.com"), "visible", id="link")

    assert url.find("link") is url
    assert await url.render_keyboard({}, mock_manager) == []
    assert await url.render_keyboard({"visible": True}, mock_manager) == [
        [LinkButton(text="Open", url="https://example.com")],
    ]


def test_find_url_for_list_item(mock_manager: DialogManager) -> None:
    url = Url(Const("Open"), Const("https://example.com"), id="link")
    group = ListGroup(url, id="links", items=["a"], item_id_getter=str)

    assert group.managed(mock_manager).find_for_item("link", "a") is url


def test_url_rejects_invalid_id() -> None:
    with pytest.raises(InvalidWidgetIdError):
        Url(Const("Open"), Const("https://example.com"), id="bad:id")
