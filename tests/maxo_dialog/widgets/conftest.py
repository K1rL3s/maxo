from unittest.mock import MagicMock, Mock

import pytest

from maxo.dialogs import DialogManager
from maxo.dialogs.api.entities import Context
from maxo.fsm.state import State
from maxo.types import Callback, MessageCallback
from tests.constants import NOW
from tests.maxo_dialog.conftest import make_user


@pytest.fixture
def mock_manager() -> DialogManager:
    manager = MagicMock()
    context = Context(
        dialog_data={},
        start_data={},
        widget_data={},
        state=State(),
        _stack_id="_stack_id",
        _intent_id="_intent_id",
    )
    manager.current_context = Mock(side_effect=lambda: context)
    manager.is_preview = MagicMock(return_value=False)
    return manager


def make_callback(payload: str) -> MessageCallback:
    return MessageCallback(
        timestamp=NOW,
        callback=Callback(
            callback_id="1",
            user=make_user(),
            timestamp=NOW,
            payload=payload,
        ),
    )
