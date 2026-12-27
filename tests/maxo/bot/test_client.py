import hashlib
import ssl
from typing import Any

import pytest
from aiohttp import ClientSession, ClientTimeout

from maxo.bot.client import CA_CERT_PATH, build_ssl_context, default_client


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


async def test_own_session_is_used_as_is() -> None:
    async with ClientSession() as session:
        client = default_client(session=session)
        assert client._session is session


async def test_built_session_gets_options() -> None:
    timeout = ClientTimeout(total=1)
    client = default_client(limit=10, timeout=timeout)
    try:
        assert client._session.timeout is timeout
        assert client._session.connector is not None
        assert client._session.connector.limit == 10
    finally:
        await client.close()


def test_ca_bundle_contains_only_russian_trusted_root_ca() -> None:
    pem = CA_CERT_PATH.read_text(encoding="ascii")
    assert pem.count("-----BEGIN CERTIFICATE-----") == 1
    der = ssl.PEM_cert_to_DER_cert(pem)
    assert hashlib.sha256(der).hexdigest() == (
        "d26d2d0231b7c39f92cc738512ba54103519e4405d68b5bd703e9788ca8ecf31"
    )
    assert der in build_ssl_context().get_ca_certs(binary_form=True)
