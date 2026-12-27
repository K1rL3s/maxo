from collections.abc import AsyncIterator
from unittest.mock import patch

import pytest
from unihttp.http import HTTPResponse

from maxo import Bot
from maxo.bot import default_client
from tests.constants import BOT_ID
from tests.factories import make_bot


@pytest.fixture
async def bot() -> AsyncIterator[Bot]:
    response = HTTPResponse(
        status_code=200,
        data={"user_id": BOT_ID, "first_name": "Bot", "is_bot": True},
        headers={},
        cookies={},
        raw_response=None,
    )
    async with default_client() as client:
        with patch.object(client, "make_request", return_value=response):
            yield make_bot(client=client)
