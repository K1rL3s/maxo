import importlib.util
import os.path
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from aiohttp import web
from aiohttp.test_utils import make_mocked_request

from maxo import Router
from maxo.dialogs import Dialog, Window
from maxo.dialogs.tools import web_preview
from maxo.dialogs.tools.web_preview import Renderer, removesuffix
from maxo.dialogs.widgets.kbd import Next
from maxo.dialogs.widgets.text import Const
from maxo.fsm import State, StatesGroup
from maxo.routing.interfaces import BaseRouter


class PreviewSG(StatesGroup):
    first = State()
    second = State()


def make_router(label: str) -> Router:
    router = Router()
    router.include(
        Dialog(
            Window(Const(label), Next(), state=PreviewSG.first),
            Window(Const("Final"), state=PreviewSG.second),
        ),
    )
    return router


router = make_router("Object")


def sync_router() -> Router:
    return make_router("Sync factory")


async def async_router() -> Router:
    return make_router("Async factory")


def test_removesuffix() -> None:
    assert removesuffix("diagram.png", ".png") == "diagram"
    assert removesuffix("diagram.svg", ".png") == "diagram.svg"


@pytest.mark.parametrize(
    ("name", "label"),
    [
        ("router", "Object"),
        ("sync_router", "Sync factory"),
        ("async_router", "Async factory"),
    ],
)
def test_renderer_loads_preview_and_simulates_buttons(name: str, label: str) -> None:
    html = Renderer(__name__, name).load_preview()

    assert label in html
    assert 'href="#PreviewSG--second"' in html


def test_disable_print_swallows_everything() -> None:
    web_preview.disable_print("a", b=1)


@pytest.fixture
def controller(monkeypatch: pytest.MonkeyPatch) -> web_preview.Controller:
    monkeypatch.setattr(web_preview, "ProcessPoolExecutor", ThreadPoolExecutor)
    return web_preview.Controller(__name__, "router")


async def test_controller_preview(controller: web_preview.Controller) -> None:
    response = await controller.preview(make_mocked_request("GET", "/"))

    assert response.text is not None
    assert "Object" in response.text
    assert response.headers["Content-Type"].startswith("text/html")


async def test_controller_transitions(
    controller: web_preview.Controller,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def render_transitions(loaded_router: BaseRouter, filename: str) -> None:
        assert loaded_router is router
        assert Path(filename).name == "transitions"
        Path(f"{filename}.png").write_bytes(b"PNG")

    monkeypatch.setattr(web_preview, "render_transitions", render_transitions)

    response = await controller.transitions(make_mocked_request("GET", "/transitions"))

    assert response.body == b"PNG"
    assert response.headers["Content-Type"] == "image/png"


def test_main_registers_routes_and_runs_app(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    started: dict[str, Any] = {}
    monkeypatch.setattr(sys, "path", list(sys.path))
    (tmp_path / "bot.py").touch()

    def run_app(app: Any, port: int, print: Any) -> None:
        started["port"] = port
        started["app"] = app

    monkeypatch.setattr(web, "run_app", run_app)
    monkeypatch.setattr(
        sys,
        "argv",
        ["maxo-dialog-preview", f"{tmp_path / 'bot'}:dialogs_router"],
    )

    web_preview.main()

    assert started["port"] == web_preview.PORT


def noop_run_app(*_args: Any, **_kwargs: Any) -> None:
    pass


def test_main_appends_module_directory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    paths: list[str] = []
    (tmp_path / "bot.py").touch()
    monkeypatch.setattr(web, "run_app", noop_run_app)
    monkeypatch.setattr(sys, "path", paths)
    monkeypatch.setattr(
        sys,
        "argv",
        ["maxo-dialog-preview", f"{tmp_path / 'bot'}:dialogs_router"],
    )

    web_preview.main()

    assert paths == [str(tmp_path)]


def test_main_help(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "argv", ["maxo-dialog-preview", "--help"])

    with pytest.raises(SystemExit) as exc_info:
        web_preview.main()

    assert exc_info.value.code == 0
    assert "module:router" in capsys.readouterr().out


@pytest.mark.parametrize("spec", ["bot", "bot:", ":router", "a:b:c"])
def test_main_rejects_invalid_app_spec(
    spec: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(web, "run_app", noop_run_app)
    monkeypatch.setattr(sys, "argv", ["maxo-dialog-preview", spec])

    with pytest.raises(SystemExit) as exc_info:
        web_preview.main()

    assert exc_info.value.code == 2
    assert "ожидается формат module:router" in capsys.readouterr().err


def test_main_rejects_py_suffix(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    (tmp_path / "bot.py").touch()
    monkeypatch.setattr(web, "run_app", noop_run_app)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(
        sys,
        "argv",
        ["maxo-dialog-preview", f"{tmp_path / 'bot.py'}:dialogs_router"],
    )

    with pytest.raises(SystemExit) as exc_info:
        web_preview.main()

    assert exc_info.value.code == 2
    assert "без .py" in capsys.readouterr().err


def test_main_rejects_missing_module(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(web, "run_app", noop_run_app)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(
        sys,
        "argv",
        ["maxo-dialog-preview", f"{tmp_path / 'missing'}:dialogs_router"],
    )

    with pytest.raises(SystemExit) as exc_info:
        web_preview.main()

    assert exc_info.value.code == 2
    assert "'missing' не найден" in capsys.readouterr().err


def test_main_splits_directory_on_altsep(monkeypatch: pytest.MonkeyPatch) -> None:
    paths: list[str] = []
    found: list[str] = []

    def find_spec(name: str) -> object:
        found.append(name)
        return object()

    monkeypatch.setattr(os.path, "sep", "\\")
    monkeypatch.setattr(os.path, "altsep", "/")
    monkeypatch.setattr(importlib.util, "find_spec", find_spec)
    monkeypatch.setattr(web, "run_app", noop_run_app)
    monkeypatch.setattr(sys, "path", paths)
    monkeypatch.setattr(sys, "argv", ["maxo-dialog-preview", "proj/bot:router"])

    web_preview.main()

    assert paths == ["proj"]
    assert found == ["bot"]


async def test_controller_transitions_without_diagrams(
    controller: web_preview.Controller,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "diagrams", None)

    response = await controller.transitions(make_mocked_request("GET", "/transitions"))

    assert response.status == 500
    assert response.text is not None
    assert "maxo[preview]" in response.text
