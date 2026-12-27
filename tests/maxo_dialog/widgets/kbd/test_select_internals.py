import operator
from typing import Any
from unittest.mock import AsyncMock

from maxo.dialogs import DialogManager
from maxo.dialogs.tools.preview import FakeManager
from maxo.dialogs.widgets.kbd import Multiselect, Radio, Select, Toggle
from maxo.dialogs.widgets.text import Format
from maxo.types import CallbackButton
from tests.maxo_dialog.widgets.conftest import make_callback

ITEMS = [("1", "Apple"), ("2", "Banana"), ("3", "Orange")]


def make_select(**kwargs: Any) -> Select[Any]:
    return Select(
        Format("{item[1]}"),
        id="sel",
        item_id_getter=operator.itemgetter(0),
        items=ITEMS,
        **kwargs,
    )


def make_radio(**kwargs: Any) -> Radio[Any]:
    return Radio(
        Format("🔘 {item[1]}"),
        Format("⚪️ {item[1]}"),
        id="fruit",
        item_id_getter=operator.itemgetter(0),
        items=ITEMS,
        **kwargs,
    )


def make_multiselect(**kwargs: Any) -> Multiselect[Any]:
    return Multiselect(
        Format("✓ {item[1]}"),
        Format("{item[1]}"),
        id="fruits",
        item_id_getter=operator.itemgetter(0),
        items=ITEMS,
        **kwargs,
    )


def make_toggle(**kwargs: Any) -> Toggle[Any]:
    return Toggle(
        Format("{item[1]}"),
        id="tog",
        item_id_getter=operator.itemgetter(0),
        items=ITEMS,
        **kwargs,
    )


class TestSelect:
    async def test_item_callback_calls_on_click(
        self,
        mock_manager: DialogManager,
    ) -> None:
        on_click = AsyncMock()
        select = make_select(on_click=on_click)

        result = await select.process_callback(
            make_callback("sel:2"),
            mock_manager.dialog(),
            mock_manager,
        )

        assert result is True
        on_click.assert_awaited_once()
        assert on_click.await_args is not None
        assert on_click.await_args.args[-1] == "2"

    async def test_render_uses_item_id_in_payload(
        self,
        mock_manager: DialogManager,
    ) -> None:
        keyboard = await make_select().render_keyboard({}, mock_manager)
        payloads = [b.payload for b in keyboard[0] if isinstance(b, CallbackButton)]

        assert payloads == ["sel:1", "sel:2", "sel:3"]


class TestStatefulSelect:
    async def test_on_item_click_runs_before_state_change(
        self,
        mock_manager: DialogManager,
    ) -> None:
        previous = []

        async def on_item_click(*_args: object) -> None:
            previous.append(radio.get_checked(mock_manager))

        radio = make_radio(on_click=on_item_click)

        await radio.process_callback(
            make_callback("fruit:2"),
            mock_manager.dialog(),
            mock_manager,
        )

        assert previous == [None]
        assert radio.get_checked(mock_manager) == "2"

    async def test_without_on_item_click(self, mock_manager: DialogManager) -> None:
        radio = make_radio()

        await radio.process_callback(
            make_callback("fruit:2"),
            mock_manager.dialog(),
            mock_manager,
        )

        assert radio.get_checked(mock_manager) == "2"


class TestRadioPreview:
    async def test_first_item_checked_in_preview(self) -> None:
        manager = FakeManager()
        manager.reset_context()

        keyboard = await make_radio().render_keyboard({}, manager)

        assert keyboard[0][0].text == "🔘 Apple"
        assert keyboard[0][1].text == "⚪️ Banana"

    async def test_unchecked_outside_preview(
        self,
        mock_manager: DialogManager,
    ) -> None:
        keyboard = await make_radio().render_keyboard({}, mock_manager)

        assert keyboard[0][0].text == "⚪️ Apple"


class TestManagedRadio:
    async def test_managed_api(self, mock_manager: DialogManager) -> None:
        managed = make_radio().managed(mock_manager)

        assert managed.get_checked() is None

        await managed.set_checked("2")

        assert managed.get_checked() == "2"
        assert managed.is_checked("2") is True
        assert managed.is_checked("1") is False


class TestMultiselectPreview:
    async def test_preview_alternates_checked_items(self) -> None:
        manager = FakeManager()
        manager.reset_context()

        keyboard = await make_multiselect().render_keyboard({}, manager)

        assert [button.text for button in keyboard[0]] == [
            "✓ Apple",
            "Banana",
            "✓ Orange",
        ]


class TestMultiselectClicks:
    async def test_click_toggles_on_and_off(
        self,
        mock_manager: DialogManager,
    ) -> None:
        multiselect = make_multiselect()

        await multiselect.process_callback(
            make_callback("fruits:2"),
            mock_manager.dialog(),
            mock_manager,
        )
        assert multiselect.is_checked("2", mock_manager)

        await multiselect.process_callback(
            make_callback("fruits:2"),
            mock_manager.dialog(),
            mock_manager,
        )
        assert not multiselect.is_checked("2", mock_manager)


class TestManagedMultiselect:
    async def test_managed_api(self, mock_manager: DialogManager) -> None:
        managed = make_multiselect().managed(mock_manager)

        await managed.set_checked("1", checked=True)

        assert managed.is_checked("1") is True
        assert managed.get_checked() == ["1"]

        await managed.reset_checked()

        assert managed.get_checked() == []


class TestToggle:
    async def test_render_shows_only_current_item(
        self,
        mock_manager: DialogManager,
    ) -> None:
        toggle = make_toggle()

        keyboard = await toggle.render_keyboard({}, mock_manager)

        assert len(keyboard[0]) == 1
        assert keyboard[0][0].text == "Apple"

    async def test_render_advances_after_click(
        self,
        mock_manager: DialogManager,
    ) -> None:
        toggle = make_toggle()
        keyboard = await toggle.render_keyboard({}, mock_manager)
        button = keyboard[0][0]
        assert isinstance(button, CallbackButton)

        await toggle.process_callback(
            make_callback(button.payload),
            mock_manager.dialog(),
            mock_manager,
        )

        keyboard = await toggle.render_keyboard({}, mock_manager)
        assert keyboard[0][0].text == "Banana"

    async def test_render_without_items(self, mock_manager: DialogManager) -> None:
        toggle: Toggle[Any] = Toggle(
            Format("{item}"),
            id="tog",
            item_id_getter=str,
            items=[],
        )

        assert await toggle.render_keyboard({}, mock_manager) == [[]]

    async def test_render_shows_selected_item(
        self,
        mock_manager: DialogManager,
    ) -> None:
        toggle = make_toggle()
        await toggle.set_checked(mock_manager.event, "3", mock_manager)

        keyboard = await toggle.render_keyboard({}, mock_manager)

        assert keyboard[0][0].text == "Orange"

    def test_managed_toggle(self, mock_manager: DialogManager) -> None:
        assert make_toggle().managed(mock_manager) is not None
