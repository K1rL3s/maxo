import pytest

from maxo import BaseMiddleware, Ctx, Dispatcher, Router
from maxo.enums import ChatType
from maxo.routing.events import MaxoUpdate
from maxo.routing.filters import AlwaysFalseFilter
from maxo.routing.interfaces import NextMiddleware
from maxo.routing.observers import UpdateObserver
from maxo.routing.sentinels import UNHANDLED
from maxo.routing.signals import BeforeStartup
from maxo.routing.utils import collect_used_updates
from maxo.types import Message, MessageBody, MessageCreated, Recipient
from tests.constants import NOW


class Enriched(MessageCreated):
    source: str


class Tagged(Enriched):
    tag: str


@pytest.fixture
def update() -> Tagged:
    return Tagged(
        message=Message(
            body=MessageBody(mid="test", seq=1),
            recipient=Recipient(chat_type=ChatType.DIALOG, chat_id=1),
            timestamp=NOW,
        ),
        timestamp=NOW,
        source="custom",
        tag="example",
    )


async def test_subclass_reaches_nested_middleware_and_handler(update: Tagged) -> None:
    dp = Dispatcher(disable_fsm=True)
    child = Router()
    dp.include(child)
    seen: list[tuple[str, MessageCreated]] = []

    def trace(name: str) -> BaseMiddleware[MessageCreated]:
        async def middleware(
            update: MessageCreated,
            ctx: Ctx,
            next: NextMiddleware[MessageCreated],
        ) -> object:
            seen.append((name, update))
            return await next(ctx)

        return middleware

    async def handle(event: MessageCreated) -> MessageCreated:
        return event

    dp.message_created.middleware.outer(trace("outer"))
    child.message_created.middleware.inner(trace("inner"))
    child.message_created.handler(handle)
    keys = tuple(child.observers)
    used = collect_used_updates(dp)

    assert await dp.feed_update(update) is update
    await dp.feed_signal(BeforeStartup())
    assert await dp.feed_update(MaxoUpdate(update=update)) is update
    assert [name for name, _ in seen] == ["outer", "inner"] * 2
    assert all(event is update for _, event in seen)
    assert tuple(child.observers) == keys
    assert collect_used_updates(dp) == used


async def test_nearest_observer_tracks_registration_changes(update: Tagged) -> None:
    dp = Dispatcher()

    async def base(event: MessageCreated) -> str:
        return "base"

    async def enriched(event: Enriched) -> str:
        return event.source

    async def exact(event: Tagged) -> str:
        return event.tag

    dp.message_created.handler(base)
    await dp.feed_signal(BeforeStartup())
    parent = UpdateObserver[Enriched]()
    parent.handler(enriched)
    leaf = UpdateObserver[Tagged]()
    leaf.handler(exact)

    assert await dp.feed_update(update) == "base"
    dp.observers[Enriched] = parent
    assert await dp.feed_update(update) == "custom"
    dp.observers.update({Tagged: leaf})
    assert await dp.feed_update(update) == "example"
    dp.observers[Tagged] = dp.message_created
    assert await dp.feed_update(update) == "base"
    dp.observers.pop(Tagged)
    assert await dp.feed_update(update) == "custom"
    del dp.observers[Enriched]
    del dp.observers[MessageCreated]
    assert await dp.feed_update(update) is UNHANDLED
    dp.observers.setdefault(Enriched, parent)
    assert await dp.feed_update(update) == "custom"


async def test_one_observer_per_router_and_subtree_filter(update: Tagged) -> None:
    dp = Dispatcher()
    child = Router()
    dp.include(child)

    async def base(event: MessageCreated) -> str:
        return "base"

    async def nested(event: MessageCreated) -> str:
        return "child"

    dp.message_created.handler(base)
    child.message_created.handler(nested)
    nearest = UpdateObserver[Enriched]()
    dp.observers[Enriched] = nearest
    assert await dp.feed_update(update) == "child"
    nearest.filter(AlwaysFalseFilter())
    assert await dp.feed_update(update) is UNHANDLED
