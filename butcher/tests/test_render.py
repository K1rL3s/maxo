"""Тесты формы сгенерированного кода."""

import json
import re
from pathlib import Path

import pytest

from butcher import emit, overrides
from butcher.overrides import ExtraExport
from butcher.profile import Enum, Field, MaxoDocument, Method, Model, build_profile
from butcher.render import docs, enums, fields, inits, methods, types, unions
from butcher.spec import load
from butcher.tests.conftest import SPEC


def _model(document: MaxoDocument, name: str) -> Model:
    return next(item for item in document.models if item.name == name)


def _enum(document: MaxoDocument, name: str) -> Enum:
    return next(item for item in document.enums if item.name == name)


def _method(document: MaxoDocument, name: str) -> Method:
    return next(item for item in document.methods if item.name == name)


def test_model_declares_base_and_tag_default(document: MaxoDocument) -> None:
    source = types.render(_model(document, "PhotoAttachment"))
    assert "class PhotoAttachment(Attachment):" in source
    assert "    type: AttachmentType = AttachmentType.IMAGE" in source
    assert "from maxo.types.attachment import Attachment" in source


def test_update_declares_bare_type_assignment(document: MaxoDocument) -> None:
    source = types.render(_model(document, "MessageCreated"))
    assert "class MessageCreated(MaxUpdate, MessageMethodsFacade):" in source
    assert "    type = UpdateType.MESSAGE_CREATED" in source


def test_comment_update_renders_comment_message(document: MaxoDocument) -> None:
    source = types.render(_model(document, "CommentCreated"))

    assert "class CommentCreated(MaxUpdate, CommentMethodsFacade):" in source
    assert "    message: CommentMessage" in source
    assert "from maxo.types.comment_message import CommentMessage" in source


def test_comment_declares_message_and_facade_bases(document: MaxoDocument) -> None:
    source = types.render(_model(document, "CommentMessage"))

    assert "class CommentMessage(Message, CommentMethodsFacade):" in source
    assert "from maxo.types.message import Message" in source
    assert "from maxo.types.facades import CommentMethodsFacade" in source


def test_model_renders_unsafe_property(document: MaxoDocument) -> None:
    source = types.render(_model(document, "Message"))
    assert "    def unsafe_url(self) -> str:" in source
    assert '            attr="url",' in source


def test_model_docstring_has_args_block(document: MaxoDocument) -> None:
    source = types.render(_model(document, "Message"))
    assert "    Args:" in source
    assert "        timestamp: Время создания сообщения" in source


def test_unsafe_properties_sorted_alphabetically(document: MaxoDocument) -> None:
    # unsafe_*-свойства идут по алфавиту имени поля, а не в порядке объявления.
    source = types.render(_model(document, "Message"))
    order = re.findall(r"def unsafe_(\w+)", source)
    assert order == sorted(order)


def test_enum_renders_extras(document: MaxoDocument) -> None:
    source = enums.render(_enum(document, "AttachmentType"))
    assert 'TEXT = "text"  # Самодельное поле' in source
    assert "    IMAGE = 'image'" in source or '    IMAGE = "image"' in source
    assert "    PHOTO = IMAGE" in source
    assert "ContentType: TypeAlias = AttachmentType  # Подражание aiogram" in source


def test_enum_single_line_description_stays_inline(document: MaxoDocument) -> None:
    source = enums.render(_enum(document, "AttachmentType"))
    assert '    """Вложение"""' in source


def test_method_renders_markers_and_dunders(document: MaxoDocument) -> None:
    source = methods.render(_method(document, "SendMessage"))
    assert "class SendMessage(MaxoMethod[Message]):" in source
    assert '    __url__ = "messages"' in source
    assert '    __method__ = "post"' in source
    assert "    chat_id: Query[Omittable[int]] = Omitted()" in source
    assert "    text: Body[str | None] = None" in source
    assert "    Источник: https://dev.max.ru/docs-api/methods/POST/messages" in source


def test_method_path_placeholder_is_snake_case(document: MaxoDocument) -> None:
    source = methods.render(_method(document, "GetChat"))
    assert '    __url__ = "chats/{chat_id}"' in source
    assert "    chat_id: Path[int]" in source


def test_comment_method_examples_match_endpoints() -> None:
    spec = json.loads(Path("max-swagger.json").read_text(encoding="utf-8"))
    comments = spec["paths"]["/messages/{messageId}/comments"]
    get_comments = comments["get"]["description"]
    send_comment = comments["post"]["description"]
    edit_comment = comments["put"]["description"]
    edit_message = spec["paths"]["/messages"]["put"]["description"]

    assert "/comments?comment_ids=" in get_comments
    assert 'curl -X POST "https://platform-api2.max.ru/messages/' in send_comment
    assert '-d \'{"text": "Новый комментарий"}\'' in send_comment
    assert "/comments?comment_id={commentId}" in edit_comment
    assert "/messages?message_id=message_id" in edit_message
    assert "/comments?comment_id=" not in edit_message


def test_unions_render_without_blank_lines(document: MaxoDocument) -> None:
    attachments = next(item for item in document.unions if item.module == "attachments")
    source = unions.render(attachments)
    assert "MediaAttachments = PhotoAttachment | VideoAttachment\n" in source
    assert "\n\nAttachments" not in source.split("MediaAttachments", 1)[1]


def test_updates_alias_is_annotated(document: MaxoDocument) -> None:
    updates = next(item for item in document.unions if item.module == "updates")
    source = unions.render(updates)
    assert "from typing import TypeAlias" in source
    assert (
        "Updates: TypeAlias = CommentCreated | CommentEdited | CommentRemoved | "
        "MessageCreated"
    ) in source


def test_init_renders_empty_all_as_tuple() -> None:
    assert inits.render([]) == "\n\n__all__ = ()\n"


def test_emit_uses_project_import_sorting(
    document: MaxoDocument,
    tmp_path: Path,
) -> None:
    emit.write(document, tmp_path)

    source = (tmp_path / "types" / "__init__.py").read_text(encoding="utf-8")
    assert "from .base import BaseUpdate, FacadeMaxoType, MaxUpdate, MaxoType" in source


def test_links_become_absolute() -> None:
    assert docs.clean("см. [тут](/docs-api#Якорь)") == (
        "см. [тут](https://dev.max.ru/docs-api#Якорь)"
    )
    assert docs.clean("см. [тут](/docs/webapps/bridge)") == (
        "см. [тут](https://dev.max.ru/docs/webapps/bridge)"
    )
    # Абсолютные ссылки не трогаем.
    assert docs.clean("[a](https://example.com)") == "[a](https://example.com)"


def test_dashes_are_normalized() -> None:
    assert docs.clean("а — б – в") == "а - б - в"


def test_br_becomes_newline() -> None:
    assert docs.clean("а<br/>б<br>в</br>г") == "а\nб\nв\nг"


def test_reflow_indents_tight_list() -> None:
    # Плотный список (пункты сразу за вводной) сдвигается вправо на 4.
    text = "Возможные значения:\n- a\n- b"
    assert docs.reflow_lists(text) == "Возможные значения:\n    - a\n    - b"


def test_reflow_leaves_loose_list() -> None:
    # Разреженный список (пустая строка перед пунктами) остаётся как есть.
    text = "Возможные значения:\n\n- a\n\n- b"
    assert docs.reflow_lists(text) == text


def test_reflow_skips_code_fence() -> None:
    # Строки внутри ``` не трогаем: там могут быть флаги curl (`-H`, `-d`).
    text = "```bash\n- H заголовок\n```\n- пункт"
    assert docs.reflow_lists(text) == "```bash\n- H заголовок\n```\n    - пункт"


def test_field_render_includes_trailing_comment() -> None:
    field = Field(
        name="text",
        annotation="str",
        omittable=True,
        comment="type: ignore[assignment]",
    )
    assert fields.render(field)[0] == (
        "    text: Omittable[str] = Omitted()  # type: ignore[assignment]"
    )


def test_reflow_detached_list_stays_aligned() -> None:
    # Оторванный список (пустая строка перед ним) не сдвигаем целиком - иначе
    # первый пункт остаётся на месте, а остальные «съезжают».
    text = "вводная:\n\n- a\n- b\n- c"
    assert docs.reflow_lists(text) == text


def test_reflow_normalizes_source_indentation() -> None:
    text = "Тип:\n  - reply\n- forward\n\n **Только reply**"

    assert docs.reflow_lists(text) == (
        "Тип:\n    - reply\n    - forward\n\n**Только reply**"
    )


def test_args_normalize_source_indentation() -> None:
    parts = docs.build_parts(
        summary=None,
        description=None,
        parameters=[
            ("type", "Тип:\n  - reply\n- forward\n\n **Только reply**"),
        ],
        reflow=True,
    )

    assert docs.render(parts) == [
        '    """',
        "    Args:",
        "        type: Тип:",
        "            - reply",
        "            - forward",
        "            **Только reply**",
        '    """',
    ]


def test_collapse_removes_blank_between_items() -> None:
    text = "- a\n\n- b\n\n- c"
    assert docs.collapse_list_blanks(text) == "- a\n- b\n- c"


def test_collapse_removes_blank_before_list() -> None:
    # Пустую строку перед списком убираем - список печатаем плотно за вводной.
    text = "вводная:\n\n- a\n- b"
    assert docs.collapse_list_blanks(text) == "вводная:\n- a\n- b"


def test_collapse_ignores_code_fence() -> None:
    text = "```\n- a\n\n- b\n```"
    assert docs.collapse_list_blanks(text) == text


def test_field_docstring_strips_trailing_whitespace() -> None:
    assert docs.render_field("строка с пробелом \nследующая") == [
        '    """',
        "    строка с пробелом",
        "    следующая",
        '    """',
    ]


def test_deprecated_method_renders_decorator(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setitem(overrides.DEPRECATED_METHODS, "GetChat", "Метод удалён")
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(SPEC), encoding="utf-8")

    source = methods.render(_method(build_profile(load(str(path))), "GetChat"))

    assert "from typing_extensions import deprecated" in source
    assert '@deprecated("Метод удалён", stacklevel=2)\nclass GetChat(' in source


def test_methods_init_marks_deprecated_extra_export(document: MaxoDocument) -> None:
    source = inits.methods(
        document,
        (ExtraExport(module="chats.get_chats", names=("GetChats",), deprecated=True),),
    )

    assert "from .chats.get_chat import GetChat\n" in source
    assert (
        "from .chats.get_chats import GetChats  # type: ignore[deprecated]\n" in source
    )


def test_member_error_code_accepts_unknown_strings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setitem(
        SPEC["components"]["schemas"],
        "FailedUserDetails",
        {
            "type": "object",
            "required": ["error_code"],
            "properties": {"error_code": {"type": "string"}},
        },
    )
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(SPEC), encoding="utf-8")

    source = types.render(_model(build_profile(load(str(path))), "FailedUserDetails"))

    assert "from maxo.errors import AddMembersErrorCode" in source
    assert "    error_code: AddMembersErrorCode | str" in source
