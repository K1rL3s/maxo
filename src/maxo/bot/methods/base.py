from typing import Any

from unihttp.http import HTTPResponse
from unihttp.method import BaseMethod

from maxo.errors.api import (
    MaxBotBadRequestError,
    MaxBotTooManyRequestsError,
    raise_api_error,
)
from maxo.types.base import MaxoType


class MaxoMethod[MethodResultT](BaseMethod[MethodResultT], MaxoType):
    """
    Базовый метод для методов Bot API Max.
    """

    def validate_response(self, response: HTTPResponse[Any]) -> None:
        # MAX иногда отвечает 200 с `success: false`/`error_code` в теле.
        data = response.data
        if (
            response.ok
            and isinstance(data, dict)
            and (data.get("error_code") or data.get("success") is False)
        ):
            raise_api_error(
                response.status_code,
                data,
                error_type=MaxBotBadRequestError,
            )

    def on_error(self, response: HTTPResponse[Any]) -> None:
        try:
            raise_api_error(response.status_code, response.data)
        except MaxBotTooManyRequestsError as error:
            for name, value in response.headers.items():
                if name.lower() == "retry-after" and isinstance(value, str):
                    error.retry_after = value
                    break
            raise
