from maxo.dialogs import Dialog, ShowMode, Window
from maxo.dialogs.widgets.kbd import SwitchTo
from maxo.dialogs.widgets.link_preview import LinkPreview
from maxo.dialogs.widgets.text import Const

from . import states
from .common import MAIN_MENU_BUTTON

LINK_PREVIEW_MENU_BUTTON = SwitchTo(
    text=Const("Back"),
    id="back",
    state=states.LinkPreview.MAIN,
    show_mode=ShowMode.SEND,
)
COMMON_TEXT = Const("Link preview for https://github.com/K1rL3s/maxo")

link_preview_dialog = Dialog(
    Window(
        COMMON_TEXT,
        Const("Default"),
        SwitchTo(
            Const("disable"),
            "_disable",
            states.LinkPreview.IS_DISABLED,
            show_mode=ShowMode.SEND,
        ),
        SwitchTo(
            Const("enable"),
            "_enable",
            states.LinkPreview.IS_ENABLED,
            show_mode=ShowMode.SEND,
        ),
        MAIN_MENU_BUTTON,
        state=states.LinkPreview.MAIN,
    ),
    Window(
        COMMON_TEXT,
        Const("is_disabled=True"),
        LinkPreview(is_disabled=True),
        LINK_PREVIEW_MENU_BUTTON,
        state=states.LinkPreview.IS_DISABLED,
    ),
    Window(
        COMMON_TEXT,
        Const("is_disabled=False"),
        LinkPreview(is_disabled=False),
        LINK_PREVIEW_MENU_BUTTON,
        state=states.LinkPreview.IS_ENABLED,
    ),
)
