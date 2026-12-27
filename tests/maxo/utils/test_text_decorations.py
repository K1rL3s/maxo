import pytest

from maxo.enums import MarkupElementType
from maxo.types import (
    EmphasizedMarkup,
    HeadingMarkup,
    HighlightedMarkup,
    LinkMarkup,
    MarkupElement,
    MarkupElements,
    MessageBody,
    MonospacedMarkup,
    StrikethroughMarkup,
    StrongMarkup,
    UnderlineMarkup,
    UserMentionMarkup,
)
from maxo.utils.formatting import Text
from maxo.utils.text_decorations import (
    TextDecoration,
    html_decoration,
    markdown_decoration,
)


class TestTextDecoration:
    @pytest.mark.parametrize(
        ("decorator", "entity", "result"),
        [
            (
                html_decoration,
                LinkMarkup(from_=0, length=4, url="https://aiogram.dev"),
                '<a href="https://aiogram.dev">test</a>',
            ),
            (html_decoration, StrongMarkup(from_=0, length=4), "<b>test</b>"),
            (html_decoration, EmphasizedMarkup(from_=0, length=4), "<i>test</i>"),
            (html_decoration, MonospacedMarkup(from_=0, length=4), "<pre>test</pre>"),
            (html_decoration, UnderlineMarkup(from_=0, length=4), "<u>test</u>"),
            (html_decoration, StrikethroughMarkup(from_=0, length=4), "<s>test</s>"),
            (
                html_decoration,
                UserMentionMarkup(from_=0, length=4, user_id=42),
                '<a href="max://user/42">test</a>',
            ),
            (
                markdown_decoration,
                LinkMarkup(from_=0, length=4, url="https://aiogram.dev"),
                "[test](https://aiogram.dev)",
            ),
            (markdown_decoration, StrongMarkup(from_=0, length=4), "**test**"),
            (markdown_decoration, EmphasizedMarkup(from_=0, length=4), "_test_"),
            (markdown_decoration, MonospacedMarkup(from_=0, length=4), "`test`"),
            (markdown_decoration, UnderlineMarkup(from_=0, length=4), "++test++"),
            (markdown_decoration, StrikethroughMarkup(from_=0, length=4), "~~test~~"),
            (
                markdown_decoration,
                UserMentionMarkup(from_=0, length=4, user_id=42),
                "[test](max://user/42)",
            ),
            (
                html_decoration,
                MarkupElement(type=MarkupElementType.QUOTE, from_=0, length=4),
                "<blockquote>test</blockquote>",
            ),
            (
                markdown_decoration,
                MarkupElement(type=MarkupElementType.QUOTE, from_=0, length=4),
                "> test",
            ),
            (
                html_decoration,
                HeadingMarkup(from_=0, length=4),
                "<h1>test</h1>",
            ),
            (
                markdown_decoration,
                HeadingMarkup(from_=0, length=4),
                "# test",
            ),
            (
                html_decoration,
                HighlightedMarkup(from_=0, length=4),
                "<mark>test</mark>",
            ),
            (
                markdown_decoration,
                HighlightedMarkup(from_=0, length=4),
                "^^test^^",
            ),
        ],
    )
    def test_apply_single_entity(
        self,
        decorator: TextDecoration,
        entity: MarkupElements,
        result: str,
    ) -> None:
        assert decorator.apply_entity(entity, "test") == result

    def test_unknown_apply_entity(self) -> None:
        assert (
            html_decoration.apply_entity(
                MarkupElement(type="unknown", from_=0, length=4),  # type: ignore[arg-type]
                "<test>",
            )
            == "&lt;test&gt;"
        )

    @pytest.mark.parametrize(
        ("decorator", "before", "after"),
        [
            (html_decoration, "test", "test"),
            (html_decoration, "test < test", "test &lt; test"),
            (html_decoration, "test > test", "test &gt; test"),
            (html_decoration, "test & test", "test &amp; test"),
            (html_decoration, "test @ test", "test @ test"),
            (markdown_decoration, "test", "test"),
            (markdown_decoration, "(test)", "\\(test\\)"),
            (markdown_decoration, "test ` test", "test \\` test"),
            (markdown_decoration, "test * test", "test \\* test"),
            (markdown_decoration, "test _ test", "test \\_ test"),
            (markdown_decoration, "x^2 + y^2", "x\\^2 \\+ y\\^2"),
        ],
    )
    def test_quote(self, decorator: TextDecoration, before: str, after: str) -> None:
        assert decorator.quote(before) == after

    @pytest.mark.parametrize(
        ("decorator", "text", "entities", "result"),
        [
            (html_decoration, "test", None, "test"),
            (html_decoration, "test", (), "test"),
            (
                html_decoration,
                "test1 test2 test3 test4 test5 test6 test7",
                (
                    StrongMarkup(from_=6, length=29),
                    UnderlineMarkup(from_=12, length=5),
                    EmphasizedMarkup(from_=24, length=5),
                ),
                "test1 <b>test2 <u>test3</u> test4 <i>test5</i> test6</b> test7",
            ),
            (
                html_decoration,
                "test1 test2 test3 test4 test5",
                (
                    StrongMarkup(from_=6, length=17),
                    UnderlineMarkup(from_=12, length=5),
                ),
                "test1 <b>test2 <u>test3</u> test4</b> test5",
            ),
            (
                html_decoration,
                "test1 test2 test3 test4",
                (
                    StrongMarkup(from_=6, length=11),
                    UnderlineMarkup(from_=12, length=5),
                ),
                "test1 <b>test2 <u>test3</u></b> test4",
            ),
            (
                html_decoration,
                "test1 test2 test3",
                (StrongMarkup(from_=6, length=5),),
                "test1 <b>test2</b> test3",
            ),
            (
                html_decoration,
                "test1 test2",
                (StrongMarkup(from_=0, length=5),),
                "<b>test1</b> test2",
            ),
            (
                html_decoration,
                "strike bold",
                (
                    StrikethroughMarkup(from_=0, length=6),
                    StrongMarkup(from_=7, length=4),
                ),
                "<s>strike</s> <b>bold</b>",
            ),
            (
                html_decoration,
                "test",
                (
                    StrikethroughMarkup(from_=0, length=4),
                    StrongMarkup(from_=0, length=4),
                ),
                "<s><b>test</b></s>",
            ),
            (
                html_decoration,
                "strikeboldunder",
                (
                    StrikethroughMarkup(from_=0, length=15),
                    StrongMarkup(from_=6, length=9),
                    UnderlineMarkup(from_=10, length=5),
                ),
                "<s>strike<b>bold<u>under</u></b></s>",
            ),
            (
                html_decoration,
                "@username",
                (
                    UserMentionMarkup(from_=0, length=9),
                    StrongMarkup(from_=0, length=9),
                ),
                "<b>@username</b>",
            ),
            (
                html_decoration,
                "test te👍🏿st test",
                (StrongMarkup(from_=5, length=8),),
                "test <b>te👍🏿st</b> test",
            ),
            (
                html_decoration,
                "👋🏾 Hi!",
                (StrongMarkup(from_=0, length=8),),
                "<b>👋🏾 Hi!</b>",
            ),
            (
                html_decoration,
                "hello",
                (StrongMarkup(from_=0, length=0),),
                "<b></b>hello",
            ),
            (
                markdown_decoration,
                "hello",
                (StrongMarkup(from_=0, length=0),),
                "****hello",
            ),
            (
                html_decoration,
                "hello",
                (StrongMarkup(from_=2, length=0),),
                "he<b></b>llo",
            ),
            (
                markdown_decoration,
                "hello",
                (StrongMarkup(from_=2, length=0),),
                "he****llo",
            ),
        ],
    )
    def test_unparse(
        self,
        decorator: TextDecoration,
        text: str,
        entities: list[MarkupElements] | None,
        result: str,
    ) -> None:
        assert decorator.unparse(text, entities) == result


class TestMarkdownDecorationBlockquote:
    @pytest.mark.parametrize(
        ("value", "result"),
        [
            ("", "> "),
            ("test", "> test"),
            ("a\nb", "> a\n> b"),
            ("a\n", "> a\n> "),
            ("a\r\nb", "> a\n> b"),
            ("a\rb", "> a\n> b"),
            ("a\r", "> a\n> "),
        ],
    )
    def test_blockquote(self, value: str, result: str) -> None:
        assert markdown_decoration.blockquote(value) == result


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
    body = MessageBody(mid="1", seq=1, text="Ivan", markup=markup)

    assert body.html_text == '<a href="max://user/0"><b>Ivan</b></a>'
    assert body.md_text == "[**Ivan**](max://user/0)"
    assert Text.from_entities("Ivan", markup).render() == ("Ivan", [bold, first])
    assert markup == [first, bold, second]


def test_different_mention_payloads_are_preserved() -> None:
    first = UserMentionMarkup(from_=0, length=4, user_link="@one")
    second = UserMentionMarkup(from_=0, length=4, user_link="@two")

    text = Text.from_entities("Name", [first, second])

    assert text.render() == ("Name", [second, first])


def test_only_identical_link_payloads_are_removed() -> None:
    first = LinkMarkup(from_=0, length=4, url="https://example.org/a")
    second = LinkMarkup(from_=0, length=4, url="https://example.org/b")
    duplicate = LinkMarkup(from_=0, length=4, url=first.url)

    text = Text.from_entities("Name", [first, second, duplicate])

    assert text.render() == ("Name", [second, first])
