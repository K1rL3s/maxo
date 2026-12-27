import json
from dataclasses import MISSING, fields, is_dataclass
from datetime import UTC, datetime
from enum import Enum
from operator import attrgetter
from types import UnionType
from typing import get_args, get_origin, get_type_hints

import pytest
from adaptix.load_error import LoadError

from maxo import types
from maxo.serialization import get_retort

EXPORTS = {name: getattr(types, name) for name in types.__all__}
MODELS = {model for model in EXPORTS.values() if is_dataclass(model)}


def sample(model: type | UnionType) -> object:
    if isinstance(model, UnionType):
        return sample(get_args(model)[0])
    if get_origin(model) is list:
        return []
    if model is datetime:
        return datetime(2026, 1, 1, microsecond=123000, tzinfo=UTC)
    if model in (str, int, float, bool):
        return model(1)
    if issubclass(model, Enum):
        return next(iter(model))
    if not is_dataclass(model):
        raise TypeError(model)

    hints = get_type_hints(model)
    return model(
        **{
            field.name: sample(hints[field.name])
            for field in fields(model)
            if field.default is MISSING and field.default_factory is MISSING
        },
    )


@pytest.mark.parametrize("model", sorted(MODELS, key=attrgetter("__name__")))
def test_exported_model_json_roundtrip(model: type[types.MaxoType]) -> None:
    retort = get_retort()
    original = sample(model)
    payload = json.loads(json.dumps(retort.dump(original)))
    restored = retort.load(payload, model)

    assert restored == original
    assert retort.dump(restored) == payload


@pytest.mark.parametrize(
    "union",
    [
        pytest.param(alias, id=name)
        for name, alias in EXPORTS.items()
        if isinstance(alias, UnionType)
    ],
)
def test_union_has_unique_required_tags(union: UnionType) -> None:
    retort = get_retort()
    key = "update_type" if union is types.Updates else "type"
    seen: set[str] = set()
    for member in get_args(union):
        original = sample(member)
        payload = json.loads(json.dumps(retort.dump(original, union)))
        tag = payload[key]
        assert tag == getattr(original, key)
        assert tag not in seen
        seen.add(tag)
        assert retort.load(payload, union) == original

        del payload[key]
        with pytest.raises(LoadError):
            retort.load(payload, member)
