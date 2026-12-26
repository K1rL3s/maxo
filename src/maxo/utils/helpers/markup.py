from maxo.types.markup_elements import MarkupElements

_LOW_SURROGATE_HIGH_BYTES = range(0xDC, 0xE0)


def valid_markup_or_empty(
    utf16_le: bytes,
    entities: list[MarkupElements],
) -> list[MarkupElements]:
    size = len(utf16_le) // 2
    for entity in entities:
        start = entity.offset
        end = start + entity.length
        if not 0 <= start <= end <= size:
            return []
        for pos in (start, end):
            if pos < size and utf16_le[pos * 2 + 1] in _LOW_SURROGATE_HIGH_BYTES:
                return []
    return entities
