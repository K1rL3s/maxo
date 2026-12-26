__all__ = (
    "MaxoDeprecationWarning",
    "MaxoRuntimeWarning",
    "MaxoWarning",
)


class MaxoWarning(Warning):
    pass


class MaxoDeprecationWarning(MaxoWarning, DeprecationWarning):
    pass


class MaxoRuntimeWarning(MaxoWarning, RuntimeWarning):
    pass
