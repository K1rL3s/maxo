from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from examples import (
    all_updates,
    bot_middlewares,
    dialogs_confirm_button,
    dialogs_form,
    dialogs_list_group,
    dialogs_parallel_callback,
    dialogs_preview,
    dialogs_two_step_media_edit,
    errors_handling,
    fsm_basic,
    fsm_router,
    send_attachments,
)
from unihttp.http import HTTPRequest, HTTPResponse

from maxo import Bot, Dispatcher
from maxo.backoff import BackoffConfig
from maxo.bot import UploadConfig, default_client
from maxo.dialogs import Dialog, setup_dialogs
from maxo.dialogs.test_tools import BotClient, MockMessageManager
from maxo.dialogs.test_tools.keyboard import InlineButtonTextLocator
from maxo.dialogs.tools import render_preview
from maxo.enums import ChatType
from maxo.errors import MaxBotServiceUnavailableError
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.routing.events import MaxoUpdate
from maxo.routing.filters import CommandStart
from maxo.routing.signals import (
    AfterShutdown,
    AfterStartup,
    BeforeShutdown,
    BeforeStartup,
)
from maxo.types import Callback, Message, MessageBody, MessageCallback, Recipient
from tests.constants import NOW, TOKEN

type Api = tuple[Bot, list[HTTPRequest]]


@pytest.fixture
async def api() -> AsyncIterator[Api]:
    requests: list[HTTPRequest] = []
    upload_url = "https://files.invalid"
    file = {
        "type": "file",
        "filename": "test.txt",
        "size": 10,
        "payload": {"token": "reuse", "url": upload_url},
    }

    async def respond(request: HTTPRequest) -> HTTPResponse[object]:
        data: dict[str, object]
        if request.url == "me":
            data = {
                "user_id": 1,
                "first_name": "bot",
                "username": "bot",
                "is_bot": True,
                "last_activity_time": 0,
            }
        elif request.url == "uploads":
            data = {"url": upload_url}
        elif request.url == upload_url:
            data = {"token": "uploaded"}
        elif request.url == "messages" and request.method.upper() == "POST":
            attachments = [file] if request.body.get("attachments") else []
            data = {
                "message": {
                    "recipient": {"chat_type": "chat", "chat_id": 42},
                    "timestamp": 0,
                    "body": {"mid": "123", "seq": 1, "attachments": attachments},
                },
            }
        elif request.url == "answers":
            data = {"success": True}
        else:
            raise AssertionError(request.url)

        if request.url != "me":
            requests.append(request)
        return HTTPResponse(
            status_code=200,
            headers={},
            data=data,
            cookies={},
            raw_response=None,
        )

    async with default_client() as client:
        with patch.object(client, "make_request", respond):
            config = UploadConfig(processing_max_delay=0)
            yield Bot(TOKEN, client=client, upload_config=config), requests


async def test_deleted_callback_gets_an_answer(api: Api) -> None:
    bot, requests = api
    client = BotClient(all_updates.dp, bot=bot)
    callback = Callback(callback_id="click", user=client.user, timestamp=NOW)
    event = MessageCallback(callback=callback, message=None, timestamp=NOW)
    await client.dp.feed_update(MaxoUpdate(update=event), bot)
    (answer,) = requests
    assert answer.url == "answers"
    assert answer.query["callback_id"] == "click"


async def test_command_arguments_and_invalid_age(api: Api) -> None:
    bot, requests = api
    client = BotClient(errors_handling.dp, bot=bot)
    await client.send("@bot /age   20")
    await client.send("/age ²")
    await client.send("/name@bot   Анна")
    assert [request.body["text"] for request in requests] == [
        "Твой возраст: 20",
        "Возраст должен быть числом",
        "Тебя зовут Анна",
    ]


async def test_survey_keeps_waiting_for_nonempty_text(api: Api) -> None:
    bot, requests = api
    client = BotClient(fsm_basic.dp, bot=bot)
    await client.send_channel_post("/start")
    assert not requests
    for text in ("/start", " ", " Оля ", "Да", "", " Python "):
        await client.send(text)
    assert (
        requests[-1].body["text"]
        == "Запомню: Оля, тебе нравится писать ботов на Python."
    )


async def test_registration_rejects_invalid_input_and_escapes_html(api: Api) -> None:
    bot, requests = api
    client = BotClient(fsm_router.dp, bot=bot)
    await client.send("/start")
    await client.send("")
    assert requests[-1].body["text"] == "Отправь текстовое сообщение"
    await client.send("А&<Б>")
    prompt = requests[-1].body
    assert "А&amp;&lt;Б&gt;" in prompt["text"]
    assert prompt["link"] is None
    await client.send("не число")
    assert "Попробуй еще раз" in requests[-1].body["text"]
    await client.send("21")
    summary = requests[-1].body["text"]
    assert "А&amp;&lt;Б&gt;" in summary
    assert "21" in summary


async def test_upload_once_and_reuse_in_group(api: Api) -> None:
    bot, requests = api
    client = BotClient(
        send_attachments.dp,
        chat_id=42,
        chat_type=ChatType.CHAT,
        bot=bot,
    )
    await client.send("/file")
    assert sum(request.url == "https://files.invalid" for request in requests) == 1
    first, second = [request for request in requests if request.url == "messages"]
    assert first.query == second.query == {"chat_id": 42}
    assert first.body["attachments"][0]["payload"] == {"token": "uploaded"}
    assert second.body["attachments"][0]["payload"] == {"token": "reuse"}


async def test_retries_are_bounded_and_do_not_repeat_sends() -> None:
    unavailable = HTTPResponse[object](
        status_code=503,
        headers={},
        data={},
        cookies={},
        raw_response=None,
    )
    async with default_client() as client:
        bot = Bot(TOKEN, client=client, middleware=[bot_middlewares.RetryMiddleware()])
        with (
            patch.object(
                client,
                "make_request",
                AsyncMock(return_value=unavailable),
            ) as request,
            patch.object(
                bot_middlewares,
                "BACKOFF",
                BackoffConfig(min_delay=0, max_delay=1, factor=2, jitter=0),
            ),
        ):
            with pytest.raises(MaxBotServiceUnavailableError):
                await bot.me()
            assert request.await_count == 4
            request.reset_mock()
            with pytest.raises(MaxBotServiceUnavailableError):
                await bot.send_message(chat_id=42, text="Привет")
            request.assert_awaited_once()


async def test_preview_returns_to_catalog_from_settings(api: Api) -> None:
    bot, _ = api
    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))
    dp.message_created.handler(dialogs_preview.on_start, CommandStart())
    dp.include(
        dialogs_preview.make_catalog_dialog(),
        dialogs_preview.make_settings_dialog(),
    )
    async with running_dialog(dp, bot) as (client, messages):
        with patch(
            "maxo.dialogs.api.entities.stack.new_id",
            side_effect=["catalog", "settings"],
        ):
            await client.send("/start")
            await client.click(
                messages.last_message(),
                InlineButtonTextLocator("Настройки"),
            )
        await client.click(messages.last_message(), InlineButtonTextLocator("← Назад"))
        assert messages.last_message().body.text == "Каталог"


@asynccontextmanager
async def running_dialog(
    dp: Dispatcher,
    bot: Bot,
) -> AsyncIterator[tuple[BotClient, MockMessageManager]]:
    messages = MockMessageManager()
    setup_dialogs(dp, message_manager=messages)
    client = BotClient(dp, bot=bot, chat_id=42, user_id=23)
    await dp.feed_signal(BeforeStartup(), bot)
    await dp.feed_signal(AfterStartup(), bot)
    try:
        yield client, messages
    finally:
        await dp.feed_signal(BeforeShutdown(), bot)
        await dp.feed_signal(AfterShutdown(), bot)


async def test_dialog_form_waits_for_a_name_and_finishes_once(api: Api) -> None:
    bot, requests = api
    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))
    dp.message_created.handler(dialogs_form.start, CommandStart())
    dp.include(deepcopy(dialogs_form.dialog))
    async with running_dialog(dp, bot) as (client, messages):
        await client.send("/start")
        for text in ("", "   "):
            await client.send(text)
            assert requests[-1].body["text"] == "Ожидался текст"
        await client.send(" Оля ")
        assert messages.last_message().body.text == "Оля! Сколько тебе лет?"
        await client.click(messages.last_message(), InlineButtonTextLocator("18-25"))
        requests.clear()
        click = await client.click(
            messages.last_message(),
            InlineButtonTextLocator("Готово"),
        )
        messages.assert_answered(click)
        assert not requests


async def test_callback_in_dialog_replies_to_the_user(api: Api) -> None:
    bot, requests = api
    client = BotClient(all_updates.dp, bot=bot, user_id=23)
    message = Message(
        sender=await bot.me(),
        recipient=Recipient(chat_type=ChatType.DIALOG, chat_id=42, user_id=23),
        body=MessageBody(mid="123", seq=1, text="Кнопка"),
        timestamp=NOW,
    )
    callback = Callback(callback_id="click", user=client.user, timestamp=NOW)
    event = MessageCallback(callback=callback, message=message, timestamp=NOW)
    await client.dp.feed_update(MaxoUpdate(update=event), bot)
    answer, reply = requests
    assert answer.url == "answers"
    assert reply.query == {"user_id": 23}


async def test_order_status_only_appears_after_confirmation(api: Api) -> None:
    bot, requests = api
    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))
    dp.message_created.handler(dialogs_confirm_button.start, CommandStart())
    dp.include(deepcopy(dialogs_confirm_button.confirm_dialog))
    async with running_dialog(dp, bot) as (client, messages):
        await client.send("/start")
        await client.click(
            messages.last_message(),
            InlineButtonTextLocator("🍕 Заказать пиццу"),
        )
        assert "Пицца заказана" not in (messages.last_message().body.text or "")
        await client.click(messages.last_message(), InlineButtonTextLocator("✅ Точно"))
        assert "Пицца заказана" in (messages.last_message().body.text or "")
        assert not requests


@pytest.mark.parametrize(
    ("dialog", "expected"),
    [
        (dialogs_confirm_button.confirm_dialog, "Заказать пиццу"),
        (dialogs_list_group.list_dialog, "Груша - 60 ₽"),
        (dialogs_parallel_callback.dialog, "Пинг"),
        (dialogs_two_step_media_edit.media_dialog, "Фото файлом - 1"),
    ],
)
async def test_dialog_preview(dialog: Dialog, expected: str, tmp_path: Path) -> None:
    preview = tmp_path / "preview.html"
    await render_preview(dialog, str(preview))
    assert expected in preview.read_text(encoding="utf-8")
