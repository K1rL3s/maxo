import ssl
from typing import Any
from unittest.mock import patch

import pytest
from aiohttp import ClientSession, ClientTimeout

from maxo.bot.client import default_client


@pytest.mark.parametrize(
    "kwargs",
    [
        {"ssl_context": ssl.create_default_context()},
        {"limit": 10},
        {"timeout": ClientTimeout(total=1)},
    ],
)
async def test_session_with_session_options_raises(kwargs: dict[str, Any]) -> None:
    async with ClientSession() as session:
        with pytest.raises(TypeError, match="can't be used with `session`"):
            default_client(session=session, **kwargs)


async def test_built_session_gets_options() -> None:
    timeout = ClientTimeout(total=1)
    with patch("aiohttp.ClientSession", wraps=ClientSession) as create_session:
        client = default_client(limit=10, timeout=timeout)
    try:
        options = create_session.call_args.kwargs
        assert options["timeout"] is timeout
        assert options["connector"].limit == 10
    finally:
        await client.close()
