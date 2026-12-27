import asyncio
import os
import stat
from collections.abc import AsyncIterator
from io import BytesIO
from pathlib import Path

import pytest
from aiohttp import ClientTimeout, web
from aiohttp.test_utils import TestServer

from maxo import Bot
from tests.factories import make_bot

_PREFIX = b"a" * (512 * 1024)
_COMPLETE = b"second download"
_ORIGINAL = b"original"


@pytest.fixture
async def download_bot() -> AsyncIterator[Bot]:
    bot = make_bot()
    try:
        yield bot
    finally:
        await bot.close()


@pytest.fixture
def finish() -> asyncio.Event:
    return asyncio.Event()


@pytest.fixture
async def server(finish: asyncio.Event) -> AsyncIterator[TestServer]:
    async def paused(request: web.Request) -> web.StreamResponse:
        response = web.StreamResponse()
        await response.prepare(request)
        await response.write(_PREFIX)
        await finish.wait()
        return response

    async def complete(request: web.Request) -> web.Response:
        return web.Response(body=_COMPLETE)

    app = web.Application()
    app.router.add_get("/paused", paused)
    app.router.add_get("/complete", complete)
    host = TestServer(app)
    async with host:
        try:
            yield host
        finally:
            finish.set()


async def _wait_for_write(directory: Path) -> None:
    while not any(p.stat().st_size > len(_ORIGINAL) for p in directory.iterdir()):
        await asyncio.sleep(0)


async def test_timeout_preserves_previous_file(
    download_bot: Bot,
    server: TestServer,
    tmp_path: Path,
) -> None:
    target = tmp_path / "file.bin"
    target.write_bytes(_ORIGINAL)
    with pytest.raises(TimeoutError):
        await download_bot.download(
            str(server.make_url("/paused")),
            str(target),
            timeout=ClientTimeout(sock_read=0.2),
        )

    assert target.read_bytes() == _ORIGINAL
    assert list(tmp_path.iterdir()) == [target]


async def test_cancellation_leaves_no_partial_file(
    download_bot: Bot,
    server: TestServer,
    tmp_path: Path,
) -> None:
    url = str(server.make_url("/paused"))
    async with asyncio.timeout(5), asyncio.TaskGroup() as tasks:
        download = tasks.create_task(download_bot.download(url, tmp_path / "file.bin"))
        await _wait_for_write(tmp_path)
        download.cancel()

    assert download.cancelled()
    assert not list(tmp_path.iterdir())


async def test_parallel_downloads_publish_only_complete_files(
    download_bot: Bot,
    server: TestServer,
    finish: asyncio.Event,
    tmp_path: Path,
) -> None:
    target = tmp_path / "file.bin"
    target.write_bytes(_ORIGINAL)
    target.chmod(0o640)
    mode = stat.S_IMODE(target.stat().st_mode)
    first_url = str(server.make_url("/paused"))
    second_url = str(server.make_url("/complete"))
    async with asyncio.timeout(5), asyncio.TaskGroup() as tasks:
        first = tasks.create_task(download_bot.download(first_url, target))
        await _wait_for_write(tmp_path)
        assert target.read_bytes() == _ORIGINAL
        assert await download_bot.download(second_url, str(target)) is None
        assert target.read_bytes() == _COMPLETE
        finish.set()

    assert first.result() is None
    assert target.read_bytes() == _PREFIX
    assert stat.S_IMODE(target.stat().st_mode) == mode
    assert list(tmp_path.iterdir()) == [target]


async def test_failed_replace_removes_temporary_file(
    download_bot: Bot,
    server: TestServer,
    tmp_path: Path,
) -> None:
    target = tmp_path / "directory"
    target.mkdir()
    with pytest.raises(OSError, match=target.name):
        await download_bot.download(str(server.make_url("/complete")), target)

    assert target.is_dir()
    assert list(tmp_path.iterdir()) == [target]


async def test_binary_stream_keeps_partial_data_and_position(
    download_bot: Bot,
    server: TestServer,
) -> None:
    stream = BytesIO()
    with pytest.raises(TimeoutError):
        await download_bot.download(
            str(server.make_url("/paused")),
            stream,
            timeout=ClientTimeout(sock_read=0.2),
        )
    assert stream.getvalue() == _PREFIX

    result = await download_bot.download(
        str(server.make_url("/complete")),
        stream,
        seek=False,
    )
    assert result is stream
    assert stream.tell() == len(_PREFIX + _COMPLETE)
    assert stream.getvalue() == _PREFIX + _COMPLETE


async def test_zero_chunk_size_does_not_replace_a_file_with_empty_data(
    download_bot: Bot,
    server: TestServer,
    tmp_path: Path,
) -> None:
    target = tmp_path / "file.bin"
    target.write_bytes(_ORIGINAL)
    url = str(server.make_url("/complete"))
    with pytest.raises(ValueError, match="chunk_size"):
        await download_bot.download(url, target, chunk_size=0)

    assert target.read_bytes() == _ORIGINAL


async def test_published_download_cannot_still_be_cancelled(
    download_bot: Bot,
    server: TestServer,
    tmp_path: Path,
) -> None:
    target = tmp_path / "file.bin"
    url = str(server.make_url("/complete"))
    async with asyncio.timeout(5), asyncio.TaskGroup() as tasks:
        download = tasks.create_task(download_bot.download(url, target))
        while not target.exists():
            await asyncio.sleep(0)
        download.cancel()

    assert not download.cancelled()
    assert target.read_bytes() == _COMPLETE


async def test_directory_suffix_does_not_overwrite_a_regular_file(
    download_bot: Bot,
    server: TestServer,
    tmp_path: Path,
) -> None:
    target = tmp_path / "file.bin"
    target.write_bytes(_ORIGINAL)
    with pytest.raises(OSError, match=target.name):
        await download_bot.download(str(server.make_url("/complete")), f"{target}/")

    assert target.read_bytes() == _ORIGINAL
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.skipif(os.name != "posix", reason="POSIX symlink and .. resolution")
async def test_download_resolves_parent_but_replaces_final_symlink(
    download_bot: Bot,
    server: TestServer,
    tmp_path: Path,
) -> None:
    store = tmp_path / "store"
    (store / "child").mkdir(parents=True)
    (store / "files").mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(store / "child", target_is_directory=True)
    original = store / "original"
    original.write_bytes(_ORIGINAL)
    target = alias / ".." / "files" / "file.bin"
    target.symlink_to(original)

    await download_bot.download(str(server.make_url("/complete")), target)

    assert not target.is_symlink()
    assert target.read_bytes() == _COMPLETE
    assert original.read_bytes() == _ORIGINAL
    assert list((store / "files").iterdir()) == [store / "files" / "file.bin"]


async def test_download_does_not_replace_fifo(
    download_bot: Bot,
    server: TestServer,
    tmp_path: Path,
) -> None:
    if not hasattr(os, "mkfifo"):
        pytest.skip("FIFO unavailable")
    target = tmp_path / "fifo"
    os.mkfifo(target)

    with pytest.raises(OSError, match=target.name):
        await download_bot.download(str(server.make_url("/complete")), target)

    assert target.is_fifo()
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.skipif(os.name != "nt", reason="Windows read-only attribute")
async def test_read_only_file_does_not_leave_a_read_only_temporary_file(
    download_bot: Bot,
    server: TestServer,
    tmp_path: Path,
) -> None:
    target = tmp_path / "file.bin"
    target.write_bytes(_ORIGINAL)
    target.chmod(stat.S_IREAD)
    try:
        with pytest.raises(PermissionError):
            await download_bot.download(str(server.make_url("/complete")), target)
        assert target.read_bytes() == _ORIGINAL
        assert list(tmp_path.iterdir()) == [target]
    finally:
        target.chmod(stat.S_IWRITE)
