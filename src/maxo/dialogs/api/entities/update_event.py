from asyncio import Future
from enum import Enum
from typing import Any

import maxo.dialogs
from maxo.fsm import State
from maxo.types import BaseUpdate, Recipient, User

from .access import AccessSettings
from .modes import ShowMode, StartMode

DIALOG_EVENT_NAME = "aiogd_update"


class DialogAction(Enum):
    DONE = "DONE"
    START = "START"
    UPDATE = "UPDATE"
    SWITCH = "SWITCH"
    FG = "FG"


class DialogUpdateEvent(BaseUpdate):
    user: User | None
    recipient: Recipient
    action: DialogAction
    data: Any
    intent_id: str | None
    stack_id: str | None
    show_mode: ShowMode | None = None
    bot: maxo.Bot

    @property
    def event_type(self) -> str:
        return DIALOG_EVENT_NAME


class DialogStartEvent(DialogUpdateEvent):
    new_state: State
    mode: StartMode
    access_settings: AccessSettings | None = None


class DialogSwitchEvent(DialogUpdateEvent):
    new_state: State


class DialogFgEvent(DialogUpdateEvent):
    entered: Future["maxo.dialogs.DialogManager"]
    exited: Future[None]
