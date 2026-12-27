class DialogsError(RuntimeError):
    pass


class InvalidStackIdError(DialogsError):
    pass


class UnknownIntent(DialogsError):
    pass


class OutdatedIntent(DialogsError):
    def __init__(self, stack_id: str, text: str) -> None:
        super().__init__(text)
        self.stack_id = stack_id


class UnknownState(DialogsError):
    pass


class DialogStackOverflow(DialogsError):
    pass


class StackAccessDeniedError(DialogsError):
    pass


class IncorrectBackgroundError(DialogsError):
    pass


class NoContextError(DialogsError):
    pass


class UnregisteredDialogError(DialogsError):
    pass


class UnregisteredWindowError(DialogsError):
    pass


class InvalidWidgetIdError(DialogsError):
    pass


class InvalidWidget(DialogsError):
    pass


class InvalidWidgetType(InvalidWidget):
    pass


class InvalidKeyboardType(DialogsError):
    pass
