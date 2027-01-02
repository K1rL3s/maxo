from dataclasses import field

from maxo.routing.filters import Payload


class Note(Payload, prefix="note", sep="--"):
    text: str
    amount: int = 1
    priority: int = field(default_factory=lambda: 5)


def test_multichar_separator_preserves_sign_and_empty_fields() -> None:
    note = Note(text="a-b", amount=-5, priority=2)
    packed = note.pack()
    assert packed == "note--a-b---5--2"
    assert Note.unpack(packed) == note
    assert Note.unpack("note--a-b----") == Note(text="a-b", amount=1, priority=5)
