import pytest
from adaptix.load_error import LoadError
from unihttp.http import HTTPResponse

from maxo.errors import (
    AddMembersErrorCode,
    MaxBotAccessDeniedError,
    MaxBotApiError,
    MaxBotAttachmentNotReadyError,
    MaxBotBadRequestError,
    MaxBotChatDeniedError,
    MaxBotChatNotFoundError,
    MaxBotErrorCode,
    MaxBotForbiddenError,
    MaxBotForbiddenTokenError,
    MaxBotInternalError,
    MaxBotInvalidPayloadError,
    MaxBotInvalidTokenError,
    MaxBotNotFoundError,
    MaxBotResourceNotFoundError,
    MaxBotServiceUnavailableError,
    MaxBotTooManyRequestsError,
    MaxBotUnauthorizedError,
    MaxBotUnknownServerError,
)
from maxo.errors.api import raise_api_error
from maxo.methods import DeleteMessage
from maxo.serialization import get_retort
from maxo.types import FailedUserDetails, ModifyMembersResult


@pytest.mark.parametrize(
    ("status", "code", "parent", "specific"),
    [
        (
            400,
            "attachment.not.ready",
            MaxBotBadRequestError,
            MaxBotAttachmentNotReadyError,
        ),
        (400, "proto.payload", MaxBotBadRequestError, MaxBotInvalidPayloadError),
        (401, "verify.token", MaxBotUnauthorizedError, MaxBotInvalidTokenError),
        (403, "verify.token", MaxBotForbiddenError, MaxBotForbiddenTokenError),
        (403, "access.denied", MaxBotForbiddenError, MaxBotAccessDeniedError),
        (403, "chat.denied", MaxBotForbiddenError, MaxBotChatDeniedError),
        (404, "chat.not.found", MaxBotNotFoundError, MaxBotChatNotFoundError),
        (404, "not.found", MaxBotNotFoundError, MaxBotResourceNotFoundError),
        (500, "internal.error", MaxBotUnknownServerError, MaxBotInternalError),
    ],
)
def test_error_code_refines_status_exception(
    status: int,
    code: str,
    parent: type[MaxBotApiError],
    specific: type[MaxBotApiError],
) -> None:
    data = {"code": code, "error": "details", "message": "failure"}

    with pytest.raises(parent) as caught:
        raise_api_error(status, data)

    error = caught.value
    assert type(error) is specific
    assert error.code == MaxBotErrorCode(code)
    assert error.error == "details"
    assert error.message == "failure"
    assert error.raw_data is data
    assert error.status_code == status


@pytest.mark.parametrize(
    ("status", "code", "expected"),
    [
        (404, "new.code", MaxBotNotFoundError),
        (400, ["not.found"], MaxBotBadRequestError),
        (429, "chat.not.found", MaxBotTooManyRequestsError),
        (500, "attachment.not.ready", MaxBotUnknownServerError),
        (503, "internal.error", MaxBotServiceUnavailableError),
    ],
)
def test_unknown_or_mismatched_code_keeps_status_exception(
    status: int,
    code: object,
    expected: type[MaxBotApiError],
) -> None:
    with pytest.raises(expected) as caught:
        raise_api_error(status, {"code": code})

    assert type(caught.value) is expected
    assert caught.value.code == str(code)


def test_attachment_marker_in_failed_result_preserves_both_codes() -> None:
    data = {
        "success": False,
        "error_code": "proto.payload",
        "error_data": "attachment.not.ready",
    }
    response = HTTPResponse(
        status_code=200,
        data=data,
        headers={},
        cookies={},
        raw_response=None,
    )

    with pytest.raises(MaxBotAttachmentNotReadyError) as caught:
        DeleteMessage(message_id="mid").validate_response(response)

    assert caught.value.status_code == 200
    assert caught.value.code == MaxBotErrorCode.PROTO_PAYLOAD
    assert caught.value.error == MaxBotErrorCode.ATTACHMENT_NOT_READY
    assert caught.value.raw_data is data


def test_partial_members_result_keeps_unknown_codes() -> None:
    data = {
        "success": False,
        "failed_user_details": [
            {"user_ids": [1], "error_code": "add.participant.privacy"},
            {"user_ids": [2], "error_code": "add.participant.not.found"},
            {"user_ids": [3], "error_code": "add.participant.new"},
        ],
    }
    retort = get_retort()
    result = retort.load(data, ModifyMembersResult)

    privacy, missing, unknown = result.unsafe_failed_user_details
    assert privacy.error_code is AddMembersErrorCode.PRIVACY
    assert missing.error_code is AddMembersErrorCode.NOT_FOUND
    assert unknown.error_code == "add.participant.new"
    assert retort.dump(result) == data


def test_non_string_member_error_code_is_rejected() -> None:
    with pytest.raises(LoadError):
        get_retort().load({"user_ids": [1], "error_code": 123}, FailedUserDetails)
