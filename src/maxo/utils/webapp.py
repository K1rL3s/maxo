"""
https://github.com/aiogram/aiogram/blob/dev-3.x/aiogram/utils/web_app.py.

https://github.com/aiogram/aiogram/blob/dev-3.x/aiogram/utils/web_app_signature.py

Original code licensed under MIT by aiogram contributors

The MIT License (MIT)

Copyright (c) 2017 - present Alex Root Junior

Permission is hereby granted, free of charge, to any person obtaining a copy of this
software and associated documentation files (the "Software"), to deal in the Software
without restriction, including without limitation the rights to use, copy, modify,
merge, publish, distribute, sublicense, and/or sell copies of the Software,
and to permit persons to whom the Software is furnished to do so, subject to the
following conditions:

The above copyright notice and this permission notice shall be included in all copies
or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED,
INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR
PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS
BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,
TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE
OR OTHER DEALINGS IN THE SOFTWARE.
"""

import hashlib
import hmac
import json
from collections.abc import Callable
from dataclasses import fields
from datetime import timedelta
from operator import itemgetter
from time import time
from typing import Any
from urllib.parse import parse_qsl

from maxo.errors.webapp import InvalidWebAppInitDataError
from maxo.types import MaxoType


class WebAppChat(MaxoType):
    id: int
    type: str


class WebAppUser(MaxoType):
    id: int
    first_name: str
    last_name: str | None = None
    username: str | None = None
    language_code: str | None = None
    photo_url: str | None = None


class WebAppInitData(MaxoType):
    ip: str | None = None
    query_id: str | None = None
    chat: WebAppChat | None = None
    user: WebAppUser
    auth_date: str | None = None
    hash: str
    start_param: str | None = None


def check_webapp_signature(
    token: str,
    init_data: str,
    *,
    max_age: timedelta | None = None,
) -> bool:
    try:
        pairs = parse_qsl(init_data, keep_blank_values=True, strict_parsing=True)
    except ValueError:
        return False
    parsed_data: dict[str, str] = {}
    for key, value in pairs:
        if key in parsed_data:
            return False
        parsed_data[key] = value
    if "hash" not in parsed_data:
        return False
    hash_ = parsed_data.pop("hash")

    data_check_string = "\n".join(
        f"{k}={v}" for k, v in sorted(parsed_data.items(), key=itemgetter(0))
    )
    secret_key = hmac.new(
        key=b"WebAppData",
        msg=token.encode(),
        digestmod=hashlib.sha256,
    )
    calculated_hash = hmac.new(
        key=secret_key.digest(),
        msg=data_check_string.encode(errors="surrogatepass"),
        digestmod=hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(
        calculated_hash.encode(),
        hash_.encode(errors="surrogatepass").lower(),
    ):
        return False
    if max_age is None:
        return True

    auth_date = parsed_data.get("auth_date", "")
    if not auth_date.isascii() or not auth_date.isdecimal():
        return False
    try:
        timestamp = int(auth_date)
    except ValueError:
        return False
    return 0 <= int(time()) - timestamp <= max_age.total_seconds()


def parse_webapp_init_data(
    init_data: str,
    *,
    loads: Callable[..., Any] = json.loads,
) -> WebAppInitData:
    result = dict(parse_qsl(init_data, keep_blank_values=True))
    try:
        chat = None
        if "chat" in result:
            chat_data = _loads(loads, result.pop("chat"))
            chat = WebAppChat(**_known_fields(WebAppChat, chat_data))
        user_data = _loads(loads, result.pop("user"))
        return WebAppInitData(
            **_known_fields(WebAppInitData, result),
            chat=chat,
            user=WebAppUser(**_known_fields(WebAppUser, user_data)),
        )
    except (AttributeError, KeyError, TypeError) as e:
        raise InvalidWebAppInitDataError(f"Invalid init data: {e!r}") from e


def safe_parse_webapp_init_data(
    token: str,
    init_data: str,
    *,
    loads: Callable[..., Any] = json.loads,
    max_age: timedelta | None = None,
) -> WebAppInitData:
    if check_webapp_signature(token, init_data, max_age=max_age):
        return parse_webapp_init_data(init_data, loads=loads)
    raise InvalidWebAppInitDataError("Invalid init data signature")


def _known_fields(model: type[MaxoType], data: dict[str, Any]) -> dict[str, Any]:
    names = {field.name for field in fields(model)}
    return {key: value for key, value in data.items() if key in names}


def _loads(loads: Callable[..., Any], value: str) -> Any:
    try:
        return loads(value)
    except Exception as e:
        raise InvalidWebAppInitDataError(f"Invalid init data: {e!r}") from e
