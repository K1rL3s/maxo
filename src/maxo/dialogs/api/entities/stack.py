import random
import string
import time
from dataclasses import dataclass, field

from maxo.dialogs.api.exceptions import DialogStackOverflow
from maxo.fsm import State
from maxo.types.attachments import Attachments

from .access import AccessSettings
from .context import Context, Data

DEFAULT_STACK_ID = ""
GROUP_STACK_ID = "<->"
_TIME_MODULUS = 100_000_000
_ID_SLOTS = 100
_STACK_LIMIT = _ID_SLOTS
_ID_SYMS = string.digits + string.ascii_letters


def new_int_id() -> int:
    timestamp = int(time.time() * 1000) % _TIME_MODULUS
    return timestamp + random.randint(0, _ID_SLOTS - 1) * _TIME_MODULUS


def id_to_str(int_id: int) -> str:
    if not int_id:
        return _ID_SYMS[0]
    base = len(_ID_SYMS)
    res = ""
    while int_id:
        int_id, mod = divmod(int_id, base)
        res += _ID_SYMS[mod]
    return res


def new_id() -> str:
    return id_to_str(new_int_id())


@dataclass(slots=True, unsafe_hash=True)
class Stack:
    _id: str = field(compare=True, default_factory=new_id)
    intents: list[str] = field(compare=False, default_factory=list)
    last_message_id: str | None = field(compare=False, default=None)
    last_sequence_id: int | None = field(compare=False, default=None)
    last_attachments: list[Attachments] = field(compare=False, default_factory=list)
    access_settings: AccessSettings | None = field(compare=False, default=None)

    @property
    def id(self) -> str:
        return self._id

    def push(self, state: State, data: Data) -> Context:
        if len(self.intents) >= _STACK_LIMIT:
            raise DialogStackOverflow(
                f"Cannot open more dialogs in current stack. "
                f"Max count is {_STACK_LIMIT}",
            )
        candidate = new_int_id()
        while (intent_id := id_to_str(candidate)) in self.intents:
            candidate = (candidate + _TIME_MODULUS) % (_ID_SLOTS * _TIME_MODULUS)
        context = Context(
            _intent_id=intent_id,
            _stack_id=self.id,
            state=state,
            start_data=data,
        )
        self.intents.append(context.id)
        return context

    def pop(self) -> str:
        return self.intents.pop()

    def last_intent_id(self) -> str:
        return self.intents[-1]

    def empty(self) -> bool:
        return not self.intents

    def default(self) -> bool:
        return self.id == DEFAULT_STACK_ID
