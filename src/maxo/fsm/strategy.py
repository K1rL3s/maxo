from enum import Enum, auto


class FSMStrategy(Enum):
    USER_IN_CHAT = auto()
    CHAT = auto()
    GLOBAL_USER = auto()

    def resolve_ids(
        self,
        chat_id: int | None,
        user_id: int | None,
    ) -> tuple[int, int] | None:
        if self is FSMStrategy.CHAT:
            user_id = chat_id
        elif self is FSMStrategy.GLOBAL_USER:
            chat_id = user_id

        if chat_id is None or user_id is None:
            return None
        return chat_id, user_id
