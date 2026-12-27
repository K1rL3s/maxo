from http.cookies import SimpleCookie
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from multidict import CIMultiDict
from unihttp.http import HTTPResponse

from maxo.bot import default_client
from maxo.bot.methods.base import MaxoMethod
from maxo.errors import (
    MaxBotApiError,
    MaxBotBadRequestError,
    MaxBotForbiddenError,
    MaxBotMethodNotAllowedError,
    MaxBotNotFoundError,
    MaxBotServiceUnavailableError,
    MaxBotTooManyRequestsError,
    MaxBotUnauthorizedError,
    MaxBotUnknownServerError,
    MaxBotUnsupportedMediaTypeError,
)
from maxo.types import FailedUserDetails, ModifyMembersResult
from tests.factories import make_bot


@pytest.mark.parametrize(
    ("status_code", "error_class"),
    [
        (400, MaxBotBadRequestError),
        (401, MaxBotUnauthorizedError),
        (403, MaxBotForbiddenError),
        (404, MaxBotNotFoundError),
        (405, MaxBotMethodNotAllowedError),
        (415, MaxBotUnsupportedMediaTypeError),
        (429, MaxBotTooManyRequestsError),
        (500, MaxBotUnknownServerError),
        (502, MaxBotApiError),
        (503, MaxBotServiceUnavailableError),
    ],
)
def test_on_error(status_code: int, error_class: type[MaxBotApiError]) -> None:
    response: HTTPResponse[dict[str, Any]] = HTTPResponse(
        status_code=status_code,
        data={},
        headers=CIMultiDict(),
        cookies=SimpleCookie(),
        raw_response=AsyncMock(),
    )
    method: MaxoMethod[object] = MaxoMethod()
    with pytest.raises(error_class) as exc_info:
        method.on_error(response)

    assert exc_info.value.status_code == status_code


def test_on_error_with_non_dict_payload() -> None:
    response = HTTPResponse(
        status_code=502,
        data="plain error",
        headers=CIMultiDict(),
        cookies=SimpleCookie(),
        raw_response=AsyncMock(),
    )
    method: MaxoMethod[object] = MaxoMethod()

    with pytest.raises(MaxBotApiError) as exc_info:
        method.on_error(response)

    assert exc_info.value.raw_data == "plain error"


def test_on_error_converts_none_message() -> None:
    response = HTTPResponse(
        status_code=400,
        data={"message": None},
        headers=CIMultiDict(),
        cookies=SimpleCookie(),
        raw_response=AsyncMock(),
    )
    method: MaxoMethod[object] = MaxoMethod()

    with pytest.raises(MaxBotBadRequestError) as exc_info:
        method.on_error(response)

    assert exc_info.value.message == ""


def test_validate_response_ok() -> None:
    response = HTTPResponse(
        status_code=200,
        data={"success": True},
        headers=CIMultiDict(),
        cookies=SimpleCookie(),
        raw_response=AsyncMock(),
    )
    method: MaxoMethod[object] = MaxoMethod()
    method.validate_response(response)
    assert response.status_code == 200


@pytest.mark.parametrize(
    ("status_code", "data", "expected_code"),
    [
        (200, {"success": False}, ""),
        (200, {"success": False, "error_code": "some_error"}, "some_error"),
        (201, {"error_code": "some_error"}, "some_error"),
    ],
)
def test_validate_response_error(
    status_code: int,
    data: dict[str, object],
    expected_code: str,
) -> None:
    response = HTTPResponse(
        status_code=status_code,
        data=data,
        headers=CIMultiDict(),
        cookies=SimpleCookie(),
        raw_response=AsyncMock(),
    )
    method: MaxoMethod[object] = MaxoMethod()

    with pytest.raises(MaxBotBadRequestError) as exc_info:
        method.validate_response(response)

    assert exc_info.value.code == expected_code
    assert exc_info.value.status_code == status_code
    assert response.status_code == status_code


async def test_add_members_returns_partial_result() -> None:
    response = HTTPResponse(
        status_code=200,
        data={
            "success": False,
            "error_code": "add.participant.privacy",
            "failed_user_ids": [3],
            "failed_user_details": [
                {"error_code": "add.participant.privacy", "user_ids": [3]},
            ],
        },
        headers={},
        cookies={},
        raw_response=None,
    )

    async with default_client() as client:
        bot = make_bot(client=client)
        with (
            patch.object(client, "make_request", return_value=response),
            pytest.warns(DeprecationWarning, match="MAX"),
        ):
            result = await bot.add_members(chat_id=1, user_ids=[2, 3])

    assert response.status_code == 200
    assert result == ModifyMembersResult(
        success=False,
        failed_user_ids=[3],
        failed_user_details=[
            FailedUserDetails(error_code="add.participant.privacy", user_ids=[3]),
        ],
    )
