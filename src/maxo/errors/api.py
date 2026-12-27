from collections.abc import Mapping
from enum import StrEnum
from typing import Any, Never

from maxo.errors.base import MaxoError


class MaxBotApiError(MaxoError):
    """Сервер возвращает это, если возникло исключение при вашем запросе."""

    code: str
    error: str
    message: str
    raw_data: Any = None
    status_code: int | None = None

    def __str__(self) -> str:
        parts: list[str] = []
        if self.status_code is not None:
            parts.append(f"status_code={self.status_code}")
        if self.code:
            parts.append(f"code={self.code!r}")
        if self.error:
            parts.append(f"error={self.error!r}")
        if self.message:
            parts.append(f"message={self.message!r}")
        if self.raw_data and not (self.code or self.error or self.message):
            parts.append(f"raw_data={self.raw_data!r}")

        return f"{self.__class__.__name__}({', '.join(parts)})"


class MaxBotClientError(MaxBotApiError): ...


class MaxBotServerError(MaxBotApiError): ...


class MaxBotBadRequestError(MaxBotClientError): ...


class MaxBotForbiddenError(MaxBotClientError): ...


class MaxBotUnauthorizedError(MaxBotClientError): ...


class MaxBotNotFoundError(MaxBotClientError): ...


class MaxBotMethodNotAllowedError(MaxBotClientError): ...


class MaxBotUnsupportedMediaTypeError(MaxBotClientError): ...


class MaxBotTooManyRequestsError(MaxBotClientError):
    retry_after: str | None = None


class MaxBotUnknownServerError(MaxBotServerError): ...


class MaxBotBadGatewayError(MaxBotServerError): ...


class MaxBotServiceUnavailableError(MaxBotServerError): ...


class RetvalReturnedError(MaxoError):
    """Сервер загрузки ответил `<retval>1</retval>` вместо токена."""

    def __str__(self) -> str:
        return (
            "Сервер загрузки вернул <retval>1</retval> вместо токена, "
            "используйте token из ответа POST /uploads"
        )


_ERRORS_BY_STATUS: dict[int, type[MaxBotApiError]] = {
    400: MaxBotBadRequestError,
    401: MaxBotUnauthorizedError,
    403: MaxBotForbiddenError,
    404: MaxBotNotFoundError,
    405: MaxBotMethodNotAllowedError,
    415: MaxBotUnsupportedMediaTypeError,
    429: MaxBotTooManyRequestsError,
    500: MaxBotUnknownServerError,
    502: MaxBotBadGatewayError,
    503: MaxBotServiceUnavailableError,
}


def api_error_type(status_code: int) -> type[MaxBotApiError]:
    error_type = _ERRORS_BY_STATUS.get(status_code)
    if error_type is not None:
        return error_type
    if status_code in range(400, 500):
        return MaxBotClientError
    if status_code in range(500, 600):
        return MaxBotServerError
    return MaxBotApiError


def raise_api_error(
    status_code: int,
    data: object,
    *,
    error_type: type[MaxBotApiError] | None = None,
    headers: Mapping[str, object] | None = None,
) -> Never:
    if isinstance(data, dict):
        code = data.get("code") or data.get("error_code")
        error = data.get("error") or data.get("error_data")
        message = data.get("message")
    else:
        code = error = None
        message = data.decode("utf-8", "replace") if isinstance(data, bytes) else data
    code = _to_str(code)
    error = _to_str(error)
    reason = code
    if (
        code in ("", MaxBotErrorCode.PROTO_PAYLOAD)
        and error == MaxBotErrorCode.ATTACHMENT_NOT_READY
    ):
        reason = error
    if error_type is None:
        error_type = api_error_type(status_code)
    error_type = _ERRORS_BY_CODE.get((error_type, reason), error_type)
    exc = error_type(
        code=code,
        error=error,
        message=_to_str(message),
        raw_data=data,
        status_code=status_code,
    )
    if isinstance(exc, MaxBotTooManyRequestsError) and headers:
        for name, value in headers.items():
            if name.lower() == "retry-after" and isinstance(value, str):
                exc.retry_after = value
                break
    raise exc


def _to_str(value: object) -> str:
    return "" if value is None else str(value)


class MaxBotErrorCode(StrEnum):
    ACCESS_DENIED = "access.denied"
    ATTACHMENT_NOT_READY = "attachment.not.ready"
    CHAT_DENIED = "chat.denied"
    CHAT_NOT_FOUND = "chat.not.found"
    INTERNAL_ERROR = "internal.error"
    NOT_FOUND = "not.found"
    PROTO_PAYLOAD = "proto.payload"
    VERIFY_TOKEN = "verify.token"  # noqa: S105


class AddMembersErrorCode(StrEnum):
    NOT_FOUND = "add.participant.not.found"
    PRIVACY = "add.participant.privacy"


class MaxBotAccessDeniedError(MaxBotForbiddenError): ...


class MaxBotAttachmentNotReadyError(MaxBotBadRequestError): ...


class MaxBotChatDeniedError(MaxBotForbiddenError): ...


class MaxBotChatNotFoundError(MaxBotNotFoundError): ...


class MaxBotForbiddenTokenError(MaxBotForbiddenError): ...


class MaxBotInternalError(MaxBotUnknownServerError): ...


class MaxBotInvalidPayloadError(MaxBotBadRequestError): ...


class MaxBotInvalidTokenError(MaxBotUnauthorizedError): ...


class MaxBotResourceNotFoundError(MaxBotNotFoundError): ...


_ERRORS_BY_CODE: dict[tuple[type[MaxBotApiError], str], type[MaxBotApiError]] = {
    (
        MaxBotBadRequestError,
        MaxBotErrorCode.ATTACHMENT_NOT_READY,
    ): MaxBotAttachmentNotReadyError,
    (MaxBotBadRequestError, MaxBotErrorCode.PROTO_PAYLOAD): MaxBotInvalidPayloadError,
    (MaxBotUnauthorizedError, MaxBotErrorCode.VERIFY_TOKEN): MaxBotInvalidTokenError,
    (MaxBotForbiddenError, MaxBotErrorCode.ACCESS_DENIED): MaxBotAccessDeniedError,
    (MaxBotForbiddenError, MaxBotErrorCode.CHAT_DENIED): MaxBotChatDeniedError,
    (MaxBotForbiddenError, MaxBotErrorCode.VERIFY_TOKEN): MaxBotForbiddenTokenError,
    (MaxBotNotFoundError, MaxBotErrorCode.CHAT_NOT_FOUND): MaxBotChatNotFoundError,
    (MaxBotNotFoundError, MaxBotErrorCode.NOT_FOUND): MaxBotResourceNotFoundError,
    (MaxBotUnknownServerError, MaxBotErrorCode.INTERNAL_ERROR): MaxBotInternalError,
}
