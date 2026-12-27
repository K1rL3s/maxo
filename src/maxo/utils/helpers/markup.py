from maxo.types.markup_elements import MarkupElements

_LOW_SURROGATE_HIGH_BYTES = range(0xDC, 0xE0)


def valid_markup_or_empty(
    utf16_le: bytes,
    entities: list[MarkupElements] | None,
) -> list[MarkupElements]:
    ordered = sorted(entities or (), key=lambda item: (item.offset, -item.length))
    size = len(utf16_le) // 2
    ends: list[int] = []
    for entity in ordered:
        start = entity.offset
        end = start + entity.length
        if not 0 <= start <= end <= size:
            return []
        for pos in (start, end):
            if pos < size and utf16_le[pos * 2 + 1] in _LOW_SURROGATE_HIGH_BYTES:
                return []
        while ends and ends[-1] <= start:
            ends.pop()
        if ends and end > ends[-1]:
            return []
        ends.append(end)
    return ordered
