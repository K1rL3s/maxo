import pytest

from maxo.bot.methods import GetUpdates
from maxo.serialization import get_retort
from maxo.types import MessageCreated
from tests.conftest import response
from tests.maxo.conftest import update_data


def test_make_response_skips_malformed_update(caplog: pytest.LogCaptureFixture) -> None:
    updates = [
        update_data("first"),
        {"update_type": "invalid_update"},
        update_data("last"),
    ]

    result = GetUpdates().make_response(
        response({"marker": 123, "updates": updates}),
        get_retort(),
    )

    assert result.marker == 123
    first, last = result.updates
    assert isinstance(first, MessageCreated)
    assert isinstance(last, MessageCreated)
    assert [first.message.body.text, last.message.body.text] == ["first", "last"]
    assert "Пропуск" in caplog.text
    assert "invalid_update" in caplog.text
