import dataclasses
from collections.abc import Callable

from maxo.types.markup_elements import MarkupElements

_LOW_SURROGATE_HIGH_BYTES = range(0xDC, 0xE0)


def _markup_boundaries(
    utf16_le: bytes,
    entities: list[MarkupElements] | None,
) -> list[tuple[int, MarkupElements | None]]:
    size = len(utf16_le) // 2
    ends: list[int] = []
    boundaries: list[tuple[int, MarkupElements | None]] = []
    for entity in _sorted_unique_entities(entities):
        start = entity.offset
        end = start + entity.length
        if not 0 <= start <= end <= size:
            return []
        for pos in (start, end):
            if pos < size and utf16_le[pos * 2 + 1] in _LOW_SURROGATE_HIGH_BYTES:
                return []
        while ends and ends[-1] <= start:
            boundaries.append((ends.pop() * 2, None))
        if ends and end > ends[-1]:
            return []
        ends.append(end)
        boundaries.append((start * 2, entity))
    boundaries.extend((end * 2, None) for end in reversed(ends))
    return boundaries


def unparse_markup[T](
    utf16_le: bytes,
    entities: list[MarkupElements] | None,
    text: Callable[[bytes], T],
    apply: Callable[[MarkupElements, list[T]], T],
) -> list[T]:
    parts: list[T] = []
    stack: list[tuple[MarkupElements, list[T]]] = []
    offset = 0
    for pos, entity in _markup_boundaries(utf16_le, entities):
        if offset < pos:
            parts.append(text(utf16_le[offset:pos]))
            offset = pos
        if entity is None:
            opening, parent = stack.pop()
            parent.append(apply(opening, parts))
            parts = parent
        else:
            stack.append((entity, parts))
            parts = []
    if offset < len(utf16_le):
        parts.append(text(utf16_le[offset:]))
    return parts


def _sorted_unique_entities(
    entities: list[MarkupElements] | None,
) -> list[MarkupElements]:
    unique: dict[tuple[type, tuple[object, ...]], MarkupElements] = {}
    for entity in entities or ():
        values = tuple(getattr(entity, f.name) for f in dataclasses.fields(entity))
        unique.setdefault((type(entity), values), entity)
    return sorted(unique.values(), key=lambda item: (item.offset, -item.length))
