import pytest

from maxo.types import EmphasizedMarkup, MarkupElements, MessageBody, StrongMarkup
from maxo.utils.formatting import Bold, Italic, Text


@pytest.mark.parametrize(
    ("offset", "length"),
    [(-1, 1), (2, -1), (6, 0), (4, 2), (3, 1), (2, 1)],
)
def test_invalid_range_discards_all_markup(offset: int, length: int) -> None:
    text = "<&😀*"
    entities: list[MarkupElements] = [
        StrongMarkup(from_=0, length=1),
        EmphasizedMarkup(from_=offset, length=length),
    ]
    body = MessageBody(mid="m", seq=1, text=text, markup=entities)

    assert body.html_text == "&lt;&amp;😀*"
    assert body.md_text == r"<&😀\*"
    assert Text.from_entities(text, entities).render() == (text, [])


def test_markup_round_trip_uses_utf16_offsets() -> None:
    text, entities = Text(Bold("😀"), Italic("ab"), Bold("")).render()
    assert entities == [
        StrongMarkup(from_=0, length=2),
        EmphasizedMarkup(from_=2, length=2),
        StrongMarkup(from_=4, length=0),
    ]
    body = MessageBody(mid="m", seq=1, text=text, markup=entities)
    assert body.html_text == "<b>😀</b><i>ab</i><b></b>"
    assert body.md_text == "**😀**_ab_****"
    assert Text.from_entities(text, entities).render() == (text, entities)
