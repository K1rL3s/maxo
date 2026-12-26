__all__ = (
    "CONTAINER_NAME",
    "inject",
)

from collections.abc import Awaitable, Callable
from typing import (
    Any,
    Concatenate,
    Final,
    ParamSpec,
    TypeVar,
    cast,
    overload,
)

try:
    from dishka import AsyncContainer
    from dishka.integrations.base import wrap_injection
except ImportError as e:
    e.add_note("* Please run `pip install maxo[dishka]`")
    raise

from maxo.dialogs import Data, DialogManager
from maxo.dialogs.api.entities import ChatEvent
from maxo.dialogs.api.internal import Widget
from maxo.dialogs.widgets.common import ManagedWidget
from maxo.integrations.dishka import CONTAINER_NAME

ON_DIALOG_EVENT_LEN_ARGS: Final = 2

_ParamsP = ParamSpec("_ParamsP")
_ReturnT = TypeVar("_ReturnT", bound=Awaitable[Any])

_EventT = TypeVar("_EventT", bound=ChatEvent)
_OnDialogEventData = TypeVar("_OnDialogEventData", bound=Data)
_OnProcessResultEventResultT = TypeVar("_OnProcessResultEventResultT")

_WidgetItemT = TypeVar("_WidgetItemT")
_WidgetT = TypeVar("_WidgetT", bound=Widget)
_ManagedWidgetT = TypeVar("_ManagedWidgetT", bound=ManagedWidget[Any])
_DialogManagerT = TypeVar("_DialogManagerT", bound=DialogManager)


def _container_getter(
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> AsyncContainer:
    if not args:
        container = kwargs[CONTAINER_NAME]
    elif len(args) == ON_DIALOG_EVENT_LEN_ARGS:
        container = args[-1].middleware_data[CONTAINER_NAME]
    else:
        container = args[2].middleware_data[CONTAINER_NAME]
    return cast(AsyncContainer, container)


@overload
def inject(
    func: Callable[
        Concatenate[
            _EventT,
            _ManagedWidgetT,
            _DialogManagerT,
            _WidgetItemT,
            _ParamsP,
        ],
        _ReturnT,
    ],
) -> Callable[
    [_EventT, _ManagedWidgetT, _DialogManagerT, _WidgetItemT],
    _ReturnT,
]: ...


@overload
def inject(
    func: Callable[
        Concatenate[
            _EventT,
            _WidgetT,
            _DialogManagerT,
            _ParamsP,
        ],
        _ReturnT,
    ],
) -> Callable[[_EventT, _WidgetT, _DialogManagerT], _ReturnT]: ...


@overload
def inject(  # type: ignore[overload-overlap]
    func: Callable[
        Concatenate[
            _OnDialogEventData,
            _OnProcessResultEventResultT,
            _DialogManagerT,
            _ParamsP,
        ],
        _ReturnT,
    ],
) -> Callable[
    [_OnDialogEventData, _OnProcessResultEventResultT, _DialogManagerT],
    _ReturnT,
]: ...


@overload
def inject(
    func: Callable[
        Concatenate[
            _OnDialogEventData,
            _DialogManagerT,
            _ParamsP,
        ],
        _ReturnT,
    ],
) -> Callable[[_OnDialogEventData, _DialogManagerT], _ReturnT]: ...


@overload
def inject(func: Callable[..., _ReturnT]) -> Callable[..., _ReturnT]: ...


def inject(func: Callable[..., _ReturnT]) -> Callable[..., _ReturnT]:
    return wrap_injection(
        func=func,
        is_async=True,
        container_getter=_container_getter,
    )
