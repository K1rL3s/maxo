import dataclasses
from typing import Any, TypeVar

from unihttp.method import BaseMethod

from maxo.bot.methods import (
    AnswerOnCallback,
    EditComment,
    EditMessage,
    EditScheduledMessage,
    SendComment,
    SendMessage,
    SendScheduledMessage,
)
from maxo.enums import TextFormat
from maxo.omit import Omittable, Omitted, is_defined, is_omitted
from maxo.types import MaxoType


class BotDefaults(MaxoType):
    """Default values for bot API calls."""

    text_format: Omittable[TextFormat | None] = None
    """Default text format for messages"""
    disable_link_preview: Omittable[bool] = Omitted()
    """Default value for disable_link_preview parameter"""


_MethodT = TypeVar("_MethodT", bound=BaseMethod[Any])
_FillT = TypeVar("_FillT", bound=MaxoType)


def _fill(obj: _FillT, defaults: BotDefaults) -> _FillT:
    changes: dict[str, object] = {}
    if hasattr(obj, "format") and is_omitted(obj.format):
        changes["format"] = defaults.text_format
    if hasattr(obj, "disable_link_preview") and is_omitted(obj.disable_link_preview):
        changes["disable_link_preview"] = defaults.disable_link_preview
    return dataclasses.replace(obj, **changes) if changes else obj


# Methods with `format`/`disable_link_preview`
# `AnswerOnCallback.message` (`NewMessageBody`) is filled separately below
METHODS_WITH_DEFAULTS = (
    AnswerOnCallback,
    EditComment,
    EditMessage,
    EditScheduledMessage,
    SendComment,
    SendMessage,
    SendScheduledMessage,
)


def apply_defaults(method: _MethodT, defaults: BotDefaults) -> _MethodT:
    if not isinstance(method, METHODS_WITH_DEFAULTS):
        return method
    filled = _fill(method, defaults)
    if isinstance(filled, AnswerOnCallback) and is_defined(filled.message):
        filled = dataclasses.replace(filled, message=_fill(filled.message, defaults))
    return filled
