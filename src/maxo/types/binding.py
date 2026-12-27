import dataclasses
import inspect
import sys
import typing
from functools import cache

import maxo.bot
import maxo.types
from maxo.types.base import FacadeMaxoType

if sys.version_info >= (3, 14):
    from annotationlib import Format


@cache
def _field_classes(class_: type) -> dict[str, tuple[type | typing.TypeVar, ...]]:
    if not dataclasses.is_dataclass(class_):
        return {}

    hints = _resolve_hints(class_)
    result: dict[str, tuple[type | typing.TypeVar, ...]] = {}
    for field in dataclasses.fields(class_):
        classes: list[type | typing.TypeVar] = []
        stack = [hints[field.name]]
        seen: set[typing.TypeAliasType] = set()
        while stack:
            value = stack.pop()
            if isinstance(value, typing.TypeAliasType):
                if value not in seen:
                    seen.add(value)
                    try:
                        stack.append(value.__value__)
                    except NameError:
                        classes.append(FacadeMaxoType)
            elif isinstance(value, (type, typing.TypeVar)):
                classes.append(value)
            else:
                stack.extend(typing.get_args(value))
                origin = typing.get_origin(value)
                if isinstance(origin, typing.TypeAliasType):
                    stack.append(origin)
        result[field.name] = tuple(classes)
    return result


@cache
def _leads_to_facade(class_: type | typing.TypeVar) -> bool:
    stack: list[type | typing.TypeVar] = [class_]
    seen: set[type] = set()
    while stack:
        current = stack.pop()
        if isinstance(current, typing.TypeVar):
            return True
        if issubclass(current, FacadeMaxoType):
            return True
        if current in seen:
            continue
        seen.add(current)
        cls: type = current
        fields = _field_classes(cls)
        for classes in fields.values():
            stack.extend(classes)
    return False


@cache
def _fields_to_bind(class_: type) -> tuple[str, ...]:
    return tuple(
        name
        for name, classes in _field_classes(class_).items()
        if any(map(_leads_to_facade, classes))
    )


def bind_bot[T](obj: T, bot: "maxo.bot.Bot | None") -> T:
    """Привязывает бота ко всем вложенным фасадам и возвращает объект."""
    stack: list[object] = [obj]
    seen: set[int] = set()

    while stack:
        node = stack.pop()
        if id(node) in seen:
            continue
        seen.add(id(node))

        if isinstance(node, (list, tuple)):
            stack.extend(node)
        elif isinstance(node, dict):  # UploadMediaResult.photos
            stack.extend(node.values())
        elif isinstance(node, BaseException):
            continue
        else:
            if isinstance(node, FacadeMaxoType):
                node._bot = bot  # noqa: SLF001
            for name in _fields_to_bind(node.__class__):  # type: ignore[arg-type]
                child = getattr(node, name)
                if child is not None:
                    stack.append(child)

    return obj


def _resolve_hints(class_: type) -> dict[str, object]:
    try:
        return typing.get_type_hints(class_)
    except NameError:
        pass

    exports = {name: getattr(maxo.types, name) for name in maxo.types.__all__}
    exports.update(Bot=maxo.bot.Bot, maxo=maxo, types=maxo.types)
    hints = {}
    for base in reversed(class_.__mro__):
        if sys.version_info >= (3, 14):
            annotations = inspect.get_annotations(base, format=Format.FORWARDREF)
        else:
            annotations = inspect.get_annotations(base)
        if not annotations:
            continue
        namespace = exports | vars(base) | vars(sys.modules[base.__module__])
        owner = type(
            base.__name__,
            (),
            {"__annotations__": annotations, "__type_params__": base.__type_params__},
        )
        hints.update(typing.get_type_hints(owner, namespace))
    return hints
