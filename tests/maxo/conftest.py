from time import get_clock_info

from unihttp.http import HTTPResponse

from maxo.backoff import BackoffConfig
from tests.conftest import message_data, response

RETRY_BACKOFF = BackoffConfig(min_delay=0.05, max_delay=0.1, factor=2, jitter=0)


def subscriptions_response(*urls: str) -> HTTPResponse[object]:
    return response({"subscriptions": [{"time": 0, "url": url} for url in urls]})


def update_data(text: str, timestamp: int = 1000) -> dict[str, object]:
    return {
        "update_type": "message_created",
        "timestamp": timestamp,
        "message": message_data(text),
    }


def assert_retry_delays(attempts: list[float]) -> None:
    first, second, third = attempts
    resolution = get_clock_info("monotonic").resolution
    assert second - first >= RETRY_BACKOFF.min_delay - resolution
    assert third - second >= RETRY_BACKOFF.max_delay - resolution
