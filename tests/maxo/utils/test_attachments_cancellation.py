import asyncio
import inspect
from collections.abc import AsyncIterator
from unittest.mock import Mock, patch

import pytest
from unihttp.http import HTTPRequest, HTTPResponse

from maxo import Bot
from maxo.bot import default_client
from maxo.enums import ChatType, UploadType
from maxo.types import Message, MessageBody, Recipient, VideoAttachmentRequest
from maxo.utils.upload_media import BufferedInputFile, InputFile
from tests.constants import NOW, TOKEN


@pytest.fixture
async def message() -> AsyncIterator[Message]:
    async def upload(request: HTTPRequest) -> HTTPResponse[object]:
        if request.url == "uploads":
            data = {"url": "https://upload.invalid"}
        else:
            (uploaded_file,) = request.file.values()
            data = {"token": uploaded_file[0]}
        return HTTPResponse(
            status_code=200,
            headers={},
            data=data,
            cookies={},
            raw_response=None,
        )

    async with default_client() as client:
        with patch.object(client, "make_request", upload):
            yield Message(
                recipient=Recipient(chat_type=ChatType.DIALOG, chat_id=1),
                body=MessageBody(mid="m", seq=1),
                timestamp=NOW,
            ).as_(Bot(TOKEN, client=client))


@pytest.mark.parametrize(
    ("stage", "failure"),
    [
        ("upload", RuntimeError),
        ("upload", asyncio.CancelledError),
        ("size", RuntimeError),
        ("mixed-size", RuntimeError),
    ],
)
async def test_failure_waits_for_sibling_cleanup_and_preserves_cause(
    message: Message,
    stage: str,
    failure: type[BaseException],
) -> None:
    started = asyncio.Event()
    closed = asyncio.Event()
    blocked: asyncio.Future[bytes] = asyncio.get_running_loop().create_future()
    error = failure("first")

    class BrokenFile(InputFile):
        type = UploadType.IMAGE
        file_name = "broken.png"

        async def read(self) -> bytes:
            await started.wait()
            raise error

    class PendingFile(InputFile):
        type = UploadType.IMAGE
        file_name = "pending.png"

        async def read(self) -> bytes:
            started.set()
            try:
                return await blocked
            except asyncio.CancelledError as exc:
                await asyncio.sleep(0)
                closed.set()
                raise OSError("cleanup") from exc

    files = [BrokenFile(), PendingFile()]
    sizes = [1, 1] if stage == "upload" else None
    batch = (
        message.build_attachments([], files=files)
        if stage == "mixed-size"
        else message.build_media_attachments(files, sizes)
    )
    async with asyncio.timeout(2):
        try:
            with pytest.raises(failure) as caught:
                await batch
            assert caught.value is error
            assert closed.is_set()
        finally:
            blocked.cancel()
            if started.is_set():
                await closed.wait()


@pytest.mark.parametrize("first", ["parent", "upload"])
async def test_parent_cancellation_waits_for_all_uploads(
    message: Message,
    first: str,
) -> None:
    started = asyncio.Barrier(3)
    closing = asyncio.Event()
    release = asyncio.Event()
    closed = asyncio.Event()
    error = OSError("upload")

    class Upload(BufferedInputFile):
        async def read(self) -> bytes:
            pending: asyncio.Future[bytes] = asyncio.get_running_loop().create_future()
            try:
                await started.wait()
                if first == "upload" and self.file_name == "fast.png":
                    raise error
                return await pending
            except asyncio.CancelledError as exc:
                if self.file_name == "fast.png":
                    raise OSError("cleanup") from exc
                closing.set()
                await release.wait()
                closed.set()
                raise

    files = [Upload.image(b"x", name) for name in ("fast.png", "slow.png")]
    async with asyncio.timeout(2), asyncio.TaskGroup() as group:
        task = group.create_task(message.build_media_attachments(files))
        try:
            await started.wait()
            if first == "parent":
                task.cancel("parent")
            await closing.wait()
            await asyncio.sleep(0)
            assert not task.done()
            task.cancel("late")
            await asyncio.sleep(0)
        finally:
            release.set()
        expected = "parent" if first == "parent" else "late"
        with pytest.raises(asyncio.CancelledError, match=expected) as caught:
            await task
        if first == "upload":
            assert caught.value.__cause__ is error
        assert closed.is_set()


async def test_parallel_uploads_keep_input_order(message: Message) -> None:
    second_read = asyncio.Event()

    class Video(BufferedInputFile):
        async def read(self) -> bytes:
            if self.file_name == "first.mp4":
                await second_read.wait()
            else:
                second_read.set()
            return await super().read()

    files = [Video.video(b"x", name) for name in ("first.mp4", "second.mp4")]
    async with asyncio.timeout(2):
        result = await message.build_media_attachments(files)
    assert result == [
        VideoAttachmentRequest.factory("first.mp4"),
        VideoAttachmentRequest.factory("second.mp4"),
    ]


async def test_rejected_upload_coroutine_is_closed(message: Message) -> None:
    loop = asyncio.get_running_loop()
    original = loop.get_task_factory()
    reject = Mock(side_effect=RuntimeError("queue full"))
    loop.set_task_factory(reject)
    try:
        with pytest.raises(RuntimeError, match="queue full"):
            await message.build_media_attachments(
                [BufferedInputFile.image(b"x", "photo.png")],
                sizes=[1],
            )
    finally:
        loop.set_task_factory(original)
    assert inspect.getcoroutinestate(reject.call_args.args[1]) == inspect.CORO_CLOSED


async def test_eager_size_failure_skips_later_files(message: Message) -> None:
    attempted: list[str] = []
    error = FileNotFoundError("broken.mp4")

    class Video(BufferedInputFile):
        async def size(self) -> int:
            attempted.append(self.file_name)
            if self.file_name == "broken.mp4":
                raise error
            return await super().size()

    files = [Video.video(b"x", name) for name in ("broken.mp4", "later.mp4")]
    loop = asyncio.get_running_loop()
    original = loop.get_task_factory()
    loop.set_task_factory(asyncio.eager_task_factory)
    try:
        with pytest.raises(FileNotFoundError) as caught:
            await message.build_media_attachments(files)
    finally:
        loop.set_task_factory(original)
    assert caught.value is error
    assert attempted == ["broken.mp4"]


async def test_failure_does_not_interrupt_timeout_cleanup(message: Message) -> None:
    closing = asyncio.Event()
    release = asyncio.Event()
    closed = asyncio.Event()

    class Video(BufferedInputFile):
        async def size(self) -> int:
            if self.file_name == "timeout":
                async with asyncio.timeout(0):
                    try:
                        await asyncio.sleep(0)
                    finally:
                        closing.set()
                        await release.wait()
                        closed.set()
            elif self.file_name == "failed":
                await closing.wait()
                raise OSError("failed")
            else:
                try:
                    await asyncio.Event().wait()
                finally:
                    release.set()
            return 1

    files = [Video.video(b"x", name) for name in ("timeout", "failed", "pending")]
    async with asyncio.timeout(2):
        with pytest.raises(OSError, match="failed"):
            await message.build_media_attachments(files)
    assert closed.is_set()
