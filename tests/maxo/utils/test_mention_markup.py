import pytest

from maxo.types import MarkupElements, MessageBody, StrongMarkup, UserMentionMarkup
from maxo.utils.formatting import Text
from maxo.utils.text_decorations import html_decoration, markdown_decoration


@pytest.mark.parametrize(
    "mention",
    [
        UserMentionMarkup(from_=0, length=4, user_link="@ivan"),
        UserMentionMarkup(from_=0, length=4, user_id=None),
    ],
)
def test_mention_without_id_keeps_escaped_text_and_formatting(
    mention: UserMentionMarkup,
) -> None:
    markup: list[MarkupElements] = [mention, StrongMarkup(from_=1, length=2)]
    body = MessageBody(mid="1", seq=1, text="<I&*", markup=markup)
    text = Text.from_entities("<I&*", markup)

    assert body.html_text == text.as_html() == "&lt;<b>I&amp;</b>*"
    assert body.md_text == text.as_markdown() == r"<**I&**\*"


def test_duplicate_mention_preserves_another_style_on_the_same_span() -> None:
    first = UserMentionMarkup(from_=0, length=4, user_id=0)
    second = UserMentionMarkup(from_=0, length=4, user_id=0)
    bold = StrongMarkup(from_=0, length=4)
    markup: list[MarkupElements] = [first, bold, second]

    assert html_decoration.unparse("Ivan", markup) == (
        '<a href="max://user/0"><b>Ivan</b></a>'
    )
    assert markdown_decoration.unparse("Ivan", markup) == "[**Ivan**](max://user/0)"
    assert Text.from_entities("Ivan", markup).render() == ("Ivan", [bold, first])
    assert markup == [first, bold, second]


def test_different_mention_payloads_are_preserved() -> None:
    first = UserMentionMarkup(from_=0, length=4, user_link="@one")
    second = UserMentionMarkup(from_=0, length=4, user_link="@two")

    text = Text.from_entities("Name", [first, second])

    assert text.render() == ("Name", [second, first])
