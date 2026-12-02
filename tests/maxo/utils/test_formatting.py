from typing import Any, get_args

import pytest

from maxo.enums import MarkupElementType
from maxo.types import StrikethroughMarkup
from maxo.types.emphasized_markup import EmphasizedMarkup
from maxo.types.markup_element import MarkupElement
from maxo.types.markup_elements import MarkupElements
from maxo.types.strong_markup import StrongMarkup
from maxo.types.underline_markup import UnderlineMarkup
from maxo.types.user_mention_markup import UserMentionMarkup
from maxo.utils.formatting import (
    NODE_TYPES,
    _MARKUP_MAP,
    BlockQuote,
    Bold,
    Heading,
    Highlighted,
    Italic,
    Link,
    Mention,
    Monospaced,
    Strikethrough,
    Text,
    Underline,
    _apply_entity,
    as_key_value,
    as_line,
    as_list,
    as_marked_list,
    as_marked_section,
    as_numbered_list,
    as_numbered_section,
    as_section,
    sizeof,
)
from maxo.utils.text_decorations import html_decoration


class TestNode:
    @pytest.mark.parametrize(
        ("node", "result"),
        [
            (
                Text("test"),
                "test",
            ),
            (
                Bold("test"),
                "<b>test</b>",
            ),
            (
                Italic("test"),
                "<i>test</i>",
            ),
            (
                Underline("test"),
                "<u>test</u>",
            ),
            (
                Strikethrough("test"),
                "<s>test</s>",
            ),
            (
                Monospaced("test"),
                "<pre>test</pre>",
            ),
            (
                Link("test", url="https://example.com"),
                '<a href="https://example.com">test</a>',
            ),
            (
                Mention("test", user_id=42),
                '<a href="max://user/42">test</a>',
            ),
            (
                BlockQuote("test"),
                "<blockquote>test</blockquote>",
            ),
            (
                Heading("test"),
                "<h1>test</h1>",
            ),
            (
                Highlighted("test"),
                "<mark>test</mark>",
            ),
        ],
    )
    def test_render_plain_only(self, node: Text, result: str) -> None:
        text, entities = node.render()
        if node.type:
            assert len(entities) == 1
            entity = entities[0]
            assert entity.type == node.type

        content = html_decoration.unparse(text, entities)
        assert content == result

    def test_render_text(self) -> None:
        node = Text("Hello, ", "World", "!")
        text, entities = node.render()
        assert text == "Hello, World!"
        assert not entities

    def test_render_nested(self) -> None:
        node = Text(
            Text("Hello, ", Bold("World"), "!"),
            "\n",
            Text(Bold("This ", Underline("is"), " test", Italic("!"))),
        )
        text, entities = node.render()
        assert text == "Hello, World!\nThis is test!"
        assert entities == [
            StrongMarkup(from_=7, length=5),
            StrongMarkup(from_=14, length=13),
            UnderlineMarkup(from_=19, length=2),
            EmphasizedMarkup(from_=26, length=1),
        ]

    def test_as_html(self) -> None:
        node = Text("Hello, ", Bold("World"), "!")
        assert node.as_html() == "Hello, <b>World</b>!"

    def test_as_markdown(self) -> None:
        node = Text("Hello, ", Bold("World"), "!")
        assert node.as_markdown() == r"Hello, **World**\!"

    def test_replace(self) -> None:
        node0 = Text("test0", param0="test1")
        node1 = node0.replace("test1", "test2", param1="test1")
        assert node0._body != node1._body
        assert node0._params != node1._params
        assert "param1" not in node0._params
        assert "param1" in node1._params

    def test_add(self) -> None:
        node0 = Text("Hello")
        node1 = Bold("World")

        node2 = node0 + Text(", ") + node1 + "!"
        assert node0 != node2
        assert node1 != node2
        assert len(node0._body) == 1
        assert len(node1._body) == 1
        assert len(node2._body) == 3

        text, _ = node2.render()
        assert text == "Hello, World!"

    def test_getitem_position(self) -> None:
        node = Text("Hello, ", Bold("World"), "!")
        with pytest.raises(TypeError):
            _ = node[2]  # type: ignore[index]

    def test_getitem_empty_slice(self) -> None:
        node = Text("Hello, ", Bold("World"), "!")
        new_node = node[:]
        assert new_node is not node
        assert isinstance(new_node, Text)
        assert new_node._body == node._body

    def test_getitem_slice_zero(self) -> None:
        node = Text("Hello, ", Bold("World"), "!")
        new_node = node[2:2]
        assert node is not new_node
        assert isinstance(new_node, Text)
        assert not new_node._body

    def test_getitem_slice_simple(self) -> None:
        node = Text("Hello, ", Bold("World"), "!")
        new_node = node[2:10]
        assert isinstance(new_node, Text)
        text, entities = new_node.render()
        assert text == "llo, Wor"
        assert len(entities) == 1
        assert entities[0].type == MarkupElementType.STRONG

    def test_getitem_slice_inside_child(self) -> None:
        node = Text("Hello, ", Bold("World"), "!")
        new_node = node[8:10]
        assert isinstance(new_node, Text)
        text, entities = new_node.render()
        assert text == "or"
        assert len(entities) == 1
        assert entities[0].type == MarkupElementType.STRONG

    def test_getitem_slice_tail(self) -> None:
        node = Text("Hello, ", Bold("World"), "!")
        new_node = node[12:13]
        assert isinstance(new_node, Text)
        text, entities = new_node.render()
        assert text == "!"
        assert not entities

    def test_from_entities(self) -> None:
        # Most of the cases covered by text_decorations module

        node = Strikethrough.from_entities(
            text="test1 test2 test3 test4 test5 test6",
            entities=[
                StrongMarkup(from_=6, length=23),
                UnderlineMarkup(from_=12, length=5),
                EmphasizedMarkup(from_=24, length=5),
            ],
        )
        assert len(node._body) == 3
        assert isinstance(node, Strikethrough)
        rendered = node.as_html()
        assert (
            rendered
            == "<s>test1 <b>test2 <u>test3</u> test4 <i>test5</i></b> test6</s>"
        )

    def test_pretty_string(self) -> None:
        node = Strikethrough.from_entities(
            text="X",
            entities=[
                UserMentionMarkup(
                    type=MarkupElementType.USER_MENTION,
                    from_=0,
                    length=1,
                    user_id=42,
                ),
            ],
        )
        expected = r"""Strikethrough(
    Mention(
        'X',
        user_id=42,
        user_link=<Omitted>
    )
)"""
        assert node.as_pretty_string(indent=True) == expected

    @pytest.mark.parametrize("markup_type", list(MarkupElementType))
    def test_render_entity_is_concrete_markup(
        self,
        markup_type: MarkupElementType,
    ) -> None:
        params: dict[MarkupElementType, dict[str, Any]] = {
            MarkupElementType.LINK: {"url": "https://example.com"},
            MarkupElementType.USER_MENTION: {"user_id": 42},
        }
        node_params = params.get(markup_type, {})
        node = NODE_TYPES[markup_type]("test", **node_params)

        _, entities = node.render()

        assert len(entities) == 1
        markup_class = type(entities[0])
        assert markup_class in get_args(MarkupElements)
        assert markup_class(from_=0, length=4, **node_params).type == markup_type

    def test_render_entity_unknown_type_falls_back_to_markup_element(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delitem(_MARKUP_MAP, MarkupElementType.QUOTE)

        _, entities = BlockQuote("test").render()

        assert type(entities[0]) is MarkupElement


class TestUtils:
    def test_apply_entity(self) -> None:
        node = _apply_entity(
            StrongMarkup(from_=0, length=4),
            "test",
        )
        assert isinstance(node, Bold)
        assert node._body == ("test",)

    def test_as_line(self) -> None:
        node = as_line("test", "test", "test")
        assert isinstance(node, Text)
        assert len(node._body) == 4  # 3 + '\\n'

    def test_line_with_sep(self) -> None:
        node = as_line("test", "test", "test", sep=" ")
        assert isinstance(node, Text)
        assert len(node._body) == 6  # 3 + 2 * ' ' + '\\n'

    def test_as_line_single_element_with_sep(self) -> None:
        node = as_line("test", sep=" ")
        assert isinstance(node, Text)
        assert len(node._body) == 2  # 1 + '\\n'

    def test_as_list(self) -> None:
        node = as_list("test", "test", "test")
        assert isinstance(node, Text)
        assert len(node._body) == 5  # 3 + 2 * '\\n' between lines

    def test_as_marked_list(self) -> None:
        node = as_marked_list("test 1", "test 2", "test 3")
        assert node.as_html() == "- test 1\n- test 2\n- test 3"

    def test_as_numbered_list(self) -> None:
        node = as_numbered_list("test 1", "test 2", "test 3", start=5)
        assert node.as_html() == "5. test 1\n6. test 2\n7. test 3"

    def test_as_section(self) -> None:
        node = as_section("title", "test 1", "test 2", "test 3")
        assert node.as_html() == "title\ntest 1test 2test 3"

    def test_as_marked_section(self) -> None:
        node = as_marked_section("Section", "test 1", "test 2", "test 3")
        assert node.as_html() == "Section\n- test 1\n- test 2\n- test 3"

    def test_as_numbered_section(self) -> None:
        node = as_numbered_section("Section", "test 1", "test 2", "test 3", start=5)
        assert node.as_html() == "Section\n5. test 1\n6. test 2\n7. test 3"

    def test_as_key_value(self) -> None:
        node = as_key_value("key", "test 1")
        assert node.as_html() == "<b>key:</b> test 1"


class TestGetItemUnicode:
    """
    Срезы по позициям в UTF-16.

    Раньше срез считал длину обычной строки через len(). Для "👋" это 1,
    а sizeof() возвращает 2, поэтому после эмодзи смещались границы среза.
    Вложенные узлы вроде Bold уже считали длину через sizeof()
    """

    # --- helpers / sanity checks ---

    def test_sizeof_emoji(self) -> None:
        assert sizeof("👋") == 2
        assert len("👋") == 1

    def test_len_of_node_with_emoji_string_body(self) -> None:
        node = Text("hi", "👋", "!")
        assert len(node) == 5

    # --- single string node ---

    def test_getitem_single_string_emoji_slice_over_emoji(self) -> None:
        node = Text("hi👋!")
        # Индексы UTF-16 в одной строке: h(0) i(1) 👋(2,3) !(4).
        sliced = node[2:4]
        text, _ = sliced.render()
        assert text == "👋"

    def test_getitem_single_string_emoji_slice_after_emoji(self) -> None:
        node = Text("hi👋!")
        sliced = node[4:5]
        text, _ = sliced.render()
        assert text == "!"

    # --- multiple string nodes ---

    def test_getitem_emoji_node_boundary(self) -> None:
        node = Text("hi", "👋", "!")
        # Границы узлов в UTF-16: h(0) i(1) | 👋(2,3) | !(4).
        sliced = node[2:4]
        text, _ = sliced.render()
        assert text == "👋"

    def test_getitem_slice_starts_after_emoji_node(self) -> None:
        node = Text("hi", "👋", "!")
        sliced = node[4:5]
        text, _ = sliced.render()
        assert text == "!"

    def test_getitem_multiple_emojis_offset_accumulation(self) -> None:
        node = Text("a", "😀", "b", "😀", "c")
        # После двух эмодзи индекс c в UTF-16 равен 6.
        assert len(node) == 7
        sliced = node[6:7]
        text, _ = sliced.render()
        assert text == "c"

    # --- Text sub-nodes (Bold etc.) are NOT affected ---

    def test_getitem_emoji_inside_bold_subnode_is_correct(self) -> None:
        node = Text("hi", Bold("👋"), "!")
        sliced = node[2:4]
        text, entities = sliced.render()
        assert text == "👋"
        assert len(entities) == 1
        assert entities[0].type == MarkupElementType.STRONG

    def test_getitem_after_bold_emoji_subnode_is_correct(self) -> None:
        node = Text("hi", Bold("👋"), "!")
        sliced = node[4:5]
        text, _ = sliced.render()
        assert text == "!"

    # --- tests for entity sort stability (same offset) ---

    def test_from_entities_same_offset_outer_arrives_last(self) -> None:
        # При равном смещении более длинный тег должен обернуть короткий.
        node = Text.from_entities(
            text="Hello",
            entities=[
                EmphasizedMarkup(from_=0, length=3),
                StrongMarkup(from_=0, length=5),
            ],
        )
        assert node.as_html() == "<b><i>Hel</i>lo</b>"

    def test_from_entities_same_offset_outer_arrives_first(self) -> None:
        node = Text.from_entities(
            text="Hello",
            entities=[
                StrongMarkup(from_=0, length=5),
                EmphasizedMarkup(from_=0, length=3),
            ],
        )
        assert node.as_html() == "<b><i>Hel</i>lo</b>"

    def test_from_entities_same_offset_triple_nesting(self) -> None:
        node = Text.from_entities(
            text="Hi! there",
            entities=[
                EmphasizedMarkup(from_=0, length=2),
                StrikethroughMarkup(from_=0, length=9),
                StrongMarkup(from_=0, length=3),
            ],
        )
        assert node.as_html() == "<s><b><i>Hi</i>!</b> there</s>"

    def test_render_same_offset_entities_ordered_by_descending_length(self) -> None:
        # При обходе дерева Italic добавляется раньше Bold. При одинаковом
        # смещении render() должен поставить более длинный Bold первым.
        node = Text(Bold(Italic("Hel"), "lo"))
        _, entities = node.render()

        bold_idx = next(
            i for i, e in enumerate(entities) if e.type == MarkupElementType.STRONG
        )
        italic_idx = next(
            i for i, e in enumerate(entities) if e.type == MarkupElementType.EMPHASIZED
        )

        assert bold_idx < italic_idx, (
            "Bold (outer, length=5) must be sorted before Italic (inner, length=3) "
            "when both share offset=0"
        )
        assert node.as_html() == "<b><i>Hel</i>lo</b>"

    def test_render_as_html_same_offset_nested(self) -> None:
        assert Bold(Italic("x"), "y").as_html() == "<b><i>x</i>y</b>"
        assert Bold(Italic("foo"), "bar").as_html() == "<b><i>foo</i>bar</b>"


class TestGetItemNonTextNode:
    def test_getitem_int_node_slice_across_boundary(self) -> None:
        node = Text(123, "abc")
        sliced = node[0:2]
        text, _ = sliced.render()
        assert text == "12"

    def test_getitem_int_node_slice_tail(self) -> None:
        node = Text(123, "abc")
        sliced = node[1:3]
        text, _ = sliced.render()
        assert text == "23"

    def test_getitem_int_node_slice_after(self) -> None:
        node = Text(123, "abc")
        sliced = node[3:6]
        text, _ = sliced.render()
        assert text == "abc"

    def test_getitem_float_node(self) -> None:
        node = Text(1.5, "x")
        sliced = node[0:3]
        text, _ = sliced.render()
        assert text == "1.5"

    def test_getitem_full_slice_keeps_original_node(self) -> None:
        node = Text(123, "abc")
        sliced = node[:]
        assert sliced._body == (123, "abc")
