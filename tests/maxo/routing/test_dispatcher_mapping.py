import pytest

from maxo.routing.dispatcher import Dispatcher


def test_dispatcher_setitem_and_getitem() -> None:
    dp = Dispatcher()

    dp["config"] = {"debug": True}

    assert dp["config"] == {"debug": True}


def test_dispatcher_getitem_missing_key_raises_key_error() -> None:
    dp = Dispatcher()

    with pytest.raises(KeyError):
        dp["missing"]


def test_dispatcher_delitem() -> None:
    dp = Dispatcher()
    dp["config"] = {"debug": True}

    del dp["config"]

    assert "config" not in dp.workflow_data


def test_dispatcher_delitem_missing_key_raises_key_error() -> None:
    dp = Dispatcher()

    with pytest.raises(KeyError):
        del dp["missing"]


def test_dispatcher_get_returns_value_when_present() -> None:
    dp = Dispatcher()
    dp["config"] = {"debug": True}

    assert dp.get("config") == {"debug": True}


def test_dispatcher_get_returns_none_by_default_when_missing() -> None:
    dp = Dispatcher()

    assert dp.get("missing") is None


def test_dispatcher_get_returns_given_default_when_missing() -> None:
    dp = Dispatcher()

    assert dp.get("missing", "fallback") == "fallback"


def test_dispatcher_item_access_shares_state_with_workflow_data() -> None:
    dp = Dispatcher()

    dp.workflow_data["config"] = {"debug": True}
    assert dp["config"] == {"debug": True}

    dp["other"] = 1
    assert dp.workflow_data["other"] == 1
