import json
import pathlib
import ssl
from collections.abc import Callable, Collection
from typing import TYPE_CHECKING, Any

from unihttp.clients.aiohttp import AiohttpAsyncClient
from unihttp.middlewares import AsyncMiddleware

from maxo.serialization import get_retort

if TYPE_CHECKING:
    from aiohttp import ClientSession, ClientTimeout

CA_CERT_PATH = pathlib.Path(__file__).with_name("russiantrustedca.pem")
BASE_URL = "https://platform-api2.max.ru/"
_DEFAULT_LIMIT = 100  # same as aiohttp `TCPConnector`


def build_ssl_context() -> ssl.SSLContext:
    context = ssl.create_default_context()
    context.load_verify_locations(cafile=CA_CERT_PATH.resolve())
    return context


def _file_host_session(*, limit: int = _DEFAULT_LIMIT) -> "ClientSession":
    from aiohttp import ClientSession, TCPConnector  # noqa: PLC0415

    from maxo.bot.middlewares.headers import CLIENT_HEADERS  # noqa: PLC0415

    return ClientSession(
        connector=TCPConnector(ssl=build_ssl_context(), limit=limit),
        headers=CLIENT_HEADERS,
    )


def default_client(
    *,
    base_url: str = BASE_URL,
    middleware: list[AsyncMiddleware] | None = None,
    ssl_context: ssl.SSLContext | None = None,
    json_dumps: Callable[[Any], str] = json.dumps,
    json_loads: Callable[[str | bytes | bytearray], Any] = json.loads,
    limit: int = _DEFAULT_LIMIT,
    timeout: "ClientTimeout | None" = None,
    session: "ClientSession | None" = None,
) -> "AiohttpAsyncClient":
    """
    Aiohttp-клиент, доверяющий корневому сертификату Минцифры.

    `ssl_context`, `limit` и `timeout` настраивают создаваемую здесь сессию,
    поэтому вместе со своей `session` они дают `TypeError`.
    Передавайте `session` с `raise_for_status=False`, чтобы maxo мог разобрать
    ответы API и выбросить соответствующие исключения.
    """
    from aiohttp import ClientSession, TCPConnector  # noqa: PLC0415

    if session is not None:
        if ssl_context is not None or limit != _DEFAULT_LIMIT or timeout is not None:
            msg = "`ssl_context`, `limit` and `timeout` can't be used with `session`"
            raise TypeError(msg)
    else:
        session = ClientSession(
            connector=TCPConnector(
                ssl=ssl_context or build_ssl_context(),
                limit=limit,
            ),
            timeout=timeout,  # None -> aiohttp default
        )
    client = _DefaultClient(
        base_url=base_url,
        request_dumper=get_retort(),
        response_loader=get_retort(),
        middleware=middleware or [],
        session=session,
        json_dumps=json_dumps,
        json_loads=json_loads,
    )
    client.header_names = session.headers.keys()
    return client


class _DefaultClient(AiohttpAsyncClient):
    __slots__ = ("header_names",)

    header_names: Collection[str]
