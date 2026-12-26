from maxo.dialogs import DialogManager
from maxo.dialogs.widgets.kbd import Button, Clipboard, CopyText, ListGroup, Row, WebApp
from maxo.dialogs.widgets.text import Const, Format
from maxo.serialization import get_retort
from maxo.types import InlineKeyboardAttachmentRequest


async def test_list_group_prefixes_only_callbacks(mock_manager: DialogManager) -> None:
    group = ListGroup(
        Row(
            Button(Const("Открыть"), id="view"),
            Clipboard(Const("Код"), Format("code-{item}")),
            CopyText(Const("Копировать"), Const("ABCD")),
        ),
        Row(
            WebApp(Const("Заказ"), Const("shop"), payload=Format("order-{item}")),
            WebApp(Const("Магазин"), Const("shop")),
        ),
        id="rows",
        items=["7", "8"],
        item_id_getter=str,
    )

    keyboard = await group.render_keyboard({}, mock_manager)
    attachment = InlineKeyboardAttachmentRequest.factory(keyboard)
    buttons = get_retort().dump(attachment)["payload"]["buttons"]

    first, first_apps, second, second_apps = buttons
    assert [btn["payload"] for btn in first] == ["rows:7:view", "code-7", "ABCD"]
    assert [btn["payload"] for btn in second] == ["rows:8:view", "code-8", "ABCD"]
    assert first_apps[0]["payload"] == "order-7"
    assert second_apps[0]["payload"] == "order-8"
    assert "payload" not in first_apps[1]
    assert "payload" not in second_apps[1]
