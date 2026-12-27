import asyncio

import pytest

from maxo import Dispatcher
from maxo.dialogs.api.entities import (
    DialogStartEvent,
    DialogSwitchEvent,
    DialogUpdateEvent,
)
from maxo.routing.observers import UpdateObserver


class DialogEvents:
    def __init__(self) -> None:
        self.dispatcher = Dispatcher(disable_fsm=True)
        self.queue: asyncio.Queue[DialogUpdateEvent] = asyncio.Queue()
        observer = UpdateObserver[DialogUpdateEvent]()
        for event_type in (DialogUpdateEvent, DialogStartEvent, DialogSwitchEvent):
            self.dispatcher.observers[event_type] = observer
        observer.handler(self.capture)

    async def capture(self, update: DialogUpdateEvent) -> None:
        self.queue.put_nowait(update)

    async def receive(self) -> DialogUpdateEvent:
        return await asyncio.wait_for(self.queue.get(), timeout=1)


@pytest.fixture
def events() -> DialogEvents:
    return DialogEvents()
