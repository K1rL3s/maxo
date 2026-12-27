from unittest.mock import patch

import pytest

from maxo.serialization import get_retort
from maxo.types import EmphasizedMarkup, MarkupElements, MessageBody, StrongMarkup
from maxo.utils.formatting import Bold, Italic, Text


@pytest.mark.parametrize(
    ("offset", "length"),
    [
        (-1, 1),
        (2, -1),
        (6, 0),
        (4, 2),
        (3, 1),
        (2, 1),
        pytest.param(1, 3, id="crossing"),
    ],
)
def test_invalid_range_discards_all_markup(offset: int, length: int) -> None:
    text = "<&😀*"
    entities: list[MarkupElements] = [
        StrongMarkup(from_=0, length=2),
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


def test_max_markup_uses_utf16_for_offset_and_length() -> None:
    text = "😀 проверка 🐍 тест"
    body = get_retort().load(
        {
            "mid": "m",
            "seq": 1,
            "text": text,
            "markup": [
                {"type": "strong", "from": 3, "length": 8},
                {"type": "emphasized", "from": 12, "length": 7},
            ],
        },
        MessageBody,
    )

    assert body.html_text == "😀 <b>проверка</b> <i>🐍 тест</i>"
    assert body.md_text == "😀 **проверка** _🐍 тест_"
    assert Text.from_entities(body.unsafe_text, body.unsafe_markup).render() == (
        text,
        [
            StrongMarkup(from_=3, length=8),
            EmphasizedMarkup(from_=12, length=7),
        ],
    )


def test_shorter_span_at_same_start_is_nested_inside_longer_span() -> None:
    inner = EmphasizedMarkup(from_=0, length=2)
    outer = StrongMarkup(from_=0, length=3)
    entities: list[MarkupElements] = [inner, outer]
    body = MessageBody(mid="m", seq=1, text="😀a", markup=entities)

    assert body.html_text == "<b><i>😀</i>a</b>"
    assert body.md_text == "**_😀_a**"
    assert Text.from_entities("😀a", entities).render() == ("😀a", [outer, inner])
    assert entities == [inner, outer]


def test_deep_markup_preserves_every_span() -> None:
    depth = 1100
    text = "a" * depth + "*"
    entities: list[MarkupElements] = [
        StrongMarkup(from_=i, length=len(text) - i) for i in range(depth)
    ]
    body = MessageBody(mid="m", seq=1, text=text, markup=entities)

    assert body.html_text == "<b>a" * depth + "*" + "</b>" * depth
    assert body.md_text == "**a" * depth + r"\*" + "**" * depth
    assert Text.from_entities(text, entities).render() == (text, entities)


def test_nested_node_can_override_render() -> None:
    node = Text("a", Bold("b"), Italic("c"))
    with patch.object(Bold, "render", return_value=("😀", [])):
        assert node.render() == ("a😀c", [EmphasizedMarkup(from_=3, length=1)])
