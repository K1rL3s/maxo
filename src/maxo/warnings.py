__all__ = (
    "MaxoDeprecationWarning",
    "MaxoRuntimeWarning",
    "MaxoWarning",
)


class MaxoWarning(Warning): ...


class MaxoDeprecationWarning(MaxoWarning, DeprecationWarning): ...


class MaxoRuntimeWarning(MaxoWarning, RuntimeWarning): ...
