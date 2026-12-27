from typing import Any

from typing_extensions import deprecated
from unihttp.http import HTTPResponse

from maxo.bot.methods.base import MaxoMethod
from maxo.bot.methods.markers import Body, Path
from maxo.types.modify_members_result import ModifyMembersResult
from maxo.warnings import MaxoDeprecationWarning


@deprecated(
    "С 9 сентября 2026 года MAX ограничил работу метода POST /chats/{chatId}/members",
    category=MaxoDeprecationWarning,
    stacklevel=2,
)
class AddMembers(MaxoMethod[ModifyMembersResult]):
    """
    Добавление участников в групповой чат

    Добавляет участников в групповой чат

     Бот, чей токен `access_token` используется для авторизации, должен быть администратором этого чата с соответствующим правом `add_remove_members`. Чтобы получить информацию о правах бота, используйте [`GET /chats/-chatId-/members/admins`](https://dev.max.ru/docs-api/methods/GET/chats/-chatId-/members/admins). Подробнее о правах - в описании [`POST /chats/{chatId}/members/admins`](https://dev.max.ru/docs-api/methods/POST/chats/-chatId-/members/admins#Доступные%20права%20администратора)

     >Добавить подписчиков в канал с помощью этого метода нельзя

    **Пример запроса**:
    ```bash
    curl -X POST "https://platform-api2.max.ru/chats/{chatId}/members" \
      -H "Authorization: {access_token}" \
      -H "Content-Type: application/json" \
      -d '{
      "user_ids": ["{user_id_1}", "{user_id_2}"]
    }'
    ```

    Args:
        chat_id: ID группового чата. Как получить ID - [на странице «Получение ID чата или канала»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)
        user_ids: Массив ID пользователей, которых вы хотите добавить в групповой чат. В одном запросе можно передать максимум 100 идентификаторов

    Источник: https://dev.max.ru/docs-api/methods/POST/chats/-chatId-/members
    """

    __url__ = "chats/{chat_id}/members"
    __method__ = "post"

    chat_id: Path[int]
    """ID группового чата. Как получить ID - [на странице «Получение ID чата или канала»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)"""

    user_ids: Body[list[int]]
    """Массив ID пользователей, которых вы хотите добавить в групповой чат. В одном запросе можно передать максимум 100 идентификаторов"""

    def validate_response(self, response: HTTPResponse[Any]) -> None:
        # AddMembers возвращает частичный результат при success=false.
        pass
