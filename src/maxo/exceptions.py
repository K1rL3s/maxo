"""Исключения maxo. Алиас `maxo.errors` для портирования ботов с `aiogram`."""

from maxo.errors.api import (
    AddMembersErrorCode,
    MaxBotAccessDeniedError,
    MaxBotApiError,
    MaxBotAttachmentNotReadyError,
    MaxBotBadGatewayError,
    MaxBotBadRequestError,
    MaxBotChatDeniedError,
    MaxBotChatNotFoundError,
    MaxBotClientError,
    MaxBotErrorCode,
    MaxBotForbiddenError,
    MaxBotForbiddenTokenError,
    MaxBotInternalError,
    MaxBotInvalidPayloadError,
    MaxBotInvalidTokenError,
    MaxBotMethodNotAllowedError,
    MaxBotNotFoundError,
    MaxBotResourceNotFoundError,
    MaxBotServerError,
    MaxBotServiceUnavailableError,
    MaxBotTooManyRequestsError,
    MaxBotUnauthorizedError,
    MaxBotUnknownServerError,
    MaxBotUnsupportedMediaTypeError,
    RetvalReturnedError,
)
from maxo.errors.base import MaxoError
from maxo.errors.network import (
    MaxBotNetworkError,
    MaxBotRequestError,
    MaxBotTimeoutError,
)
from maxo.errors.payload import InvalidPayloadError
from maxo.errors.routing import CycleRoutersError, RouterAlreadyIncludedError
from maxo.errors.subscriptions import UnsubscribeError
from maxo.errors.types import AttributeIsEmptyError
from maxo.errors.webapp import InvalidWebAppInitDataError

__all__ = (
    "AddMembersErrorCode",
    "AttributeIsEmptyError",
    "CycleRoutersError",
    "InvalidPayloadError",
    "InvalidWebAppInitDataError",
    "MaxBotAccessDeniedError",
    "MaxBotApiError",
    "MaxBotAttachmentNotReadyError",
    "MaxBotBadGatewayError",
    "MaxBotBadRequestError",
    "MaxBotChatDeniedError",
    "MaxBotChatNotFoundError",
    "MaxBotClientError",
    "MaxBotErrorCode",
    "MaxBotForbiddenError",
    "MaxBotForbiddenTokenError",
    "MaxBotInternalError",
    "MaxBotInvalidPayloadError",
    "MaxBotInvalidTokenError",
    "MaxBotMethodNotAllowedError",
    "MaxBotNetworkError",
    "MaxBotNotFoundError",
    "MaxBotRequestError",
    "MaxBotResourceNotFoundError",
    "MaxBotServerError",
    "MaxBotServiceUnavailableError",
    "MaxBotTimeoutError",
    "MaxBotTooManyRequestsError",
    "MaxBotUnauthorizedError",
    "MaxBotUnknownServerError",
    "MaxBotUnsupportedMediaTypeError",
    "MaxoError",
    "RetvalReturnedError",
    "RouterAlreadyIncludedError",
    "UnsubscribeError",
)
