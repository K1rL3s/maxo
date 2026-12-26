import pytest

from maxo import Ctx
from maxo.routing.filters import AlwaysFalseFilter, BaseFilter, Command
from maxo.types.base import BaseUpdate


class MyTestFilter(BaseFilter[BaseUpdate]):
    async def __call__(self, update: BaseUpdate, ctx: Ctx) -> bool:
        return True


async def test_filter_and() -> None:
    assert await (MyTestFilter() & MyTestFilter())(BaseUpdate(), Ctx({}))
    assert not await (MyTestFilter() & AlwaysFalseFilter())(BaseUpdate(), Ctx({}))
    assert not await (AlwaysFalseFilter() & UnexpectedFilter())(BaseUpdate(), Ctx({}))


async def test_filter_or() -> None:
    assert await (AlwaysFalseFilter() | MyTestFilter())(BaseUpdate(), Ctx({}))
    assert not await (AlwaysFalseFilter() | AlwaysFalseFilter())(BaseUpdate(), Ctx({}))
    assert await (MyTestFilter() | UnexpectedFilter())(BaseUpdate(), Ctx({}))


async def test_filter_invert() -> None:
    assert not await (~MyTestFilter())(BaseUpdate(), Ctx({}))
    assert await (~AlwaysFalseFilter())(BaseUpdate(), Ctx({}))


def test_filter_and_not_filter() -> None:
    f1 = MyTestFilter()
    with pytest.raises(TypeError):
        f1 & "not a filter"


def test_filter_or_not_filter() -> None:
    f1 = MyTestFilter()
    with pytest.raises(TypeError):
        f1 | "not a filter"


def test_filter_string_includes_positional_and_named_arguments() -> None:
    command = Command("one", "two", prefix="!")
    assert str(command) == (
        "Command('one', 'two', prefix='!', ignore_case=False, ignore_mention=False)"
    )


class UnexpectedFilter(BaseFilter[BaseUpdate]):
    async def __call__(self, update: BaseUpdate, ctx: Ctx) -> bool:
        pytest.fail("Второй фильтр не должен вызываться")
