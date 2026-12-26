from enum import Enum, IntEnum

import pytest

from maxo import Ctx
from maxo.routing.filters import Payload
from maxo.types import Callback, MessageCallback, User
from tests.constants import NOW


class Level(IntEnum):
    LOW = -1
    NEUTRAL = 0
    HIGH = 2


class Code(Enum):
    TWO = "2"


class ChangeLevel(Payload, prefix="level"):
    value: Level
    previous: Level | None
    code: Code


def test_int_enum_round_trip_preserves_string_enum() -> None:
    data = ChangeLevel(value=Level.HIGH, previous=Level.LOW, code=Code.TWO)

    decoded = ChangeLevel.unpack(data.pack())

    assert decoded.value is Level.HIGH
    assert decoded.previous is Level.LOW
    assert decoded.code is Code.TWO


@pytest.mark.parametrize("raw", ["3", "high"])
def test_invalid_int_enum_member(raw: str) -> None:
    with pytest.raises(ValueError, match="Cannot decode value="):
        ChangeLevel.unpack(f"level:{raw}::2")


async def test_filter_stores_int_enum_and_empty_optional() -> None:
    update = MessageCallback(
        timestamp=NOW,
        callback=Callback(
            callback_id="id",
            timestamp=NOW,
            payload="level:0::2",
            user=User(user_id=1, first_name="U", is_bot=False, last_activity_time=NOW),
        ),
    )
    ctx = Ctx({})

    assert await ChangeLevel.filter()(update, ctx)
    assert ctx["payload"].value is Level.NEUTRAL
    assert ctx["payload"].previous is None
