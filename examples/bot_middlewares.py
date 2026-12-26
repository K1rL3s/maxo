import asyncio
import logging
import os

from unihttp.http import HTTPRequest, HTTPResponse
from unihttp.middlewares import AsyncHandler, AsyncMiddleware

from maxo import Bot
from maxo.backoff import Backoff, BackoffConfig
from maxo.bot import default_client
from maxo.errors import MaxBotNetworkError, MaxBotServerError

logger = logging.getLogger(__name__)

BACKOFF = BackoffConfig(min_delay=1.0, max_delay=5.0, factor=1.3, jitter=0.1)
MAX_RETRIES = 3


class LoggingMiddleware(AsyncMiddleware):
    async def handle(
        self,
        request: HTTPRequest,
        next_handler: AsyncHandler,
    ) -> HTTPResponse[object]:
        logger.info("Метод запроса %s", request.method)
        response = await next_handler(request)
        logger.info("Код ответа %d", response.status_code)
        return response


class RetryMiddleware(AsyncMiddleware):
    async def handle(
        self,
        request: HTTPRequest,
        next_handler: AsyncHandler,
    ) -> HTTPResponse[object]:
        backoff = Backoff(BACKOFF)
        while True:
            try:
                return await next_handler(request)
            except (MaxBotNetworkError, MaxBotServerError):
                if request.method.upper() != "GET" or backoff.counter >= MAX_RETRIES:
                    raise
                backoff.next()
                logger.warning("Повтор GET через %.1f с", backoff.current_delay)
                await backoff.sleep()


async def main() -> None:
    token = os.environ["TOKEN"]
    async with default_client(middleware=[LoggingMiddleware()]) as client:
        bot = Bot(token=token, client=client, middleware=[RetryMiddleware()])
        info = await bot.me()
        print(f"{info.first_name} (ID {info.user_id})")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
