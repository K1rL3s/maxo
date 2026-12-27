from unittest.mock import MagicMock, patch

import pytest
from adaptix.load_error import LoadError
from unihttp.http import HTTPResponse

from maxo.bot.methods import GetUpdates
from maxo.types import Message, MessageCreated
from maxo.types.update_list import UpdateList
from tests.constants import NOW


def test_make_response_skips_malformed_update() -> None:
    get_updates = GetUpdates()

    raw_response = {
        "marker": 123,
        "updates": [
            {
                "update_type": "message_created",
                "update": {"message": {"body": {"mid": "1"}}, "timestamp": 123},
            },
            {"update_type": "invalid_update", "update": {}},
        ],
    }
    mock_response = MagicMock(spec=HTTPResponse)
    mock_response.data = raw_response
    mock_response.status = 200

    mock_loader = MagicMock()
    mock_message = MagicMock(spec=Message)
    valid_update = MessageCreated(message=mock_message, timestamp=NOW)
    mock_loader.load.side_effect = [
        valid_update,
        LoadError("Item level error"),
    ]

    with patch(
        "maxo.bot.methods.subscriptions.get_updates.loggers.methods",
    ) as mock_logger:
        result = get_updates.make_response(mock_response, mock_loader)

    assert isinstance(result, UpdateList)
    assert result.marker == 123
    assert result.updates == [valid_update]

    mock_logger.warning.assert_called_once_with(
        "Пропуск незагружаемого апдейта. Сообщите об этой ошибке в "
        "https://github.com/K1rL3s/maxo/issues. Тело апдейта: %s",
        {"update_type": "invalid_update", "update": {}},
        exc_info=True,
    )
    assert mock_loader.load.call_count == 2


@pytest.mark.parametrize(
    "raw_data",
    [
        None,
        "invalid",
        ["not", "dict"],
        {},
        {"updates": "not_a_list"},
        {"updates": [], "marker": "not_an_int"},
        {"updates": [], "marker": True},
    ],
)
def test_make_response_raises_load_error_on_invalid_root(raw_data: object) -> None:
    get_updates = GetUpdates()
    mock_response = MagicMock(spec=HTTPResponse)
    mock_response.data = raw_data
    mock_loader = MagicMock()

    with pytest.raises(LoadError):
        get_updates.make_response(mock_response, mock_loader)

    mock_loader.load.assert_not_called()
