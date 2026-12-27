from typing import Any

from unihttp.http import HTTPResponse
from unihttp.method import BaseMethod

from maxo.errors.api import MaxBotBadRequestError, raise_api_error
from maxo.types.base import MaxoType


class MaxoMethod[MethodResultT](BaseMethod[MethodResultT], MaxoType):
    def validate_response(self, response: HTTPResponse[Any]) -> None:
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
        raise_api_error(response.status_code, response.data)
