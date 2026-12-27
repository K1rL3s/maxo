import sys
from collections import UserDict
from dataclasses import replace
from importlib import import_module
from unittest.mock import AsyncMock, MagicMock

import pytest
from bson import BSON
from pymongo import AsyncMongoClient, ReturnDocument

from maxo.fsm import FSMContext, State
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.fsm.storages.pymongo import PyMongoStorage

from .conftest import make_key


class Collection:
    def __init__(self) -> None:
        self.documents: dict[str, BSON] = {}

    async def update_one(
        self,
        query: dict[str, str],
        update: dict[str, dict[str, object]],
        *,
        upsert: bool,
    ) -> None:
        key = query["_id"]
        if upsert or key in self.documents:
            self.documents[key] = BSON.encode({"_id": key, **update["$set"]})

    async def find_one(self, query: dict[str, str]) -> dict[str, object] | None:
        document = self.documents.get(query["_id"])
        return document.decode() if document is not None else None

    async def delete_one(self, query: dict[str, str]) -> None:
        self.documents.pop(query["_id"], None)


async def test_pymongo_context_keeps_state_and_data_separate() -> None:
    client = MagicMock(spec=AsyncMongoClient)
    collection = Collection()
    client.__getitem__.return_value = {"states_and_data": collection}
    storage = PyMongoStorage(client)
    state = FSMContext(storage, make_key())

    assert await state.get_state() is None
    assert await state.get_data() == {}
    assert await state.update_data() == {}
    assert await state.get_value("unknown", "fallback") == "fallback"

    await state.set_state(State("name", group_name="Form"))
    data = UserDict[str, object]({"_id": "dialog", "answers": ["A"]})
    await state.set_data(data)
    data.clear()
    saved = await state.get_data()
    assert saved == {"_id": "dialog", "answers": ["A"]}
    saved.clear()
    assert await state.get_value("_id") == "dialog"
    await state.set_data({"age": 20})
    assert await state.update_data() == {"age": 20}
    assert await state.get_state() == "Form:name"

    await state.set_state(None)
    assert await state.get_state() is None
    assert await state.get_data() == {"age": 20}
    await state.set_state(State("age", group_name="Form"))
    await state.set_data({})
    assert await state.get_state() == "Form:age"
    assert await state.get_data() == {}
    await state.set_data({"age": 20})
    await state.clear()
    assert collection.documents == {}
    await storage.close()
    client.close.assert_awaited_once_with()


async def test_pymongo_merges_data_in_one_database_operation() -> None:
    client = MagicMock(spec=AsyncMongoClient)
    collection = client["maxo_fsm"]["states_and_data"]
    result = {"_id": "dialog", "name": "$data", "nested": {"answer": 2}}
    collection.find_one_and_update = AsyncMock(return_value={"data": result})
    state = FSMContext(PyMongoStorage(client), make_key())
    changes = {"name": "$data", "nested": {"answer": 2}}

    assert await state.update_data(changes) == result
    collection.find_one_and_update.assert_awaited_once_with(
        {"_id": "fsm:-42:42:data"},
        [{"$set": {"data": {"$mergeObjects": ["$data", {"$literal": changes}]}}}],
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    collection.find_one.assert_not_called()
    collection.update_one.assert_not_called()


async def test_pymongo_uses_configured_bot_and_dialog_keys() -> None:
    client = MagicMock(spec=AsyncMongoClient)
    collection = Collection()
    client.__getitem__.return_value = {"steps": collection}
    storage = PyMongoStorage(
        client,
        key_builder=DefaultKeyBuilder(with_bot_id=True, with_destiny=True),
        db_name="bots",
        collection_name="steps",
    )
    key = replace(make_key(), destiny="aiogd:context:example")
    await storage.set_data(key, {"_id": "example"})
    assert await storage.get_data(replace(key, bot_id=2)) == {}
    assert await storage.get_data(make_key()) == {}
    assert await storage.get_data(key) == {"_id": "example"}
    assert "fsm:-42:42:1:aiogd:context:example:data" in collection.documents


async def test_pymongo_from_url_without_server() -> None:
    storage = PyMongoStorage.from_url(
        "mongodb://localhost:27017",
        connection_kwargs={"connect": False},
        db_name="bots",
        collection_name="steps",
    )
    try:
        assert storage.collection.full_name == "bots.steps"
        with pytest.raises(ValueError, match="with_destiny"):
            await storage.get_state(replace(make_key(), destiny="another"))
    finally:
        await storage.close()


def test_pymongo_missing_driver_shows_install_hint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = "maxo.fsm.storages.pymongo"
    monkeypatch.delitem(sys.modules, module)
    monkeypatch.setitem(sys.modules, "pymongo", None)

    with pytest.raises(ModuleNotFoundError, match=r"maxo\[pymongo\]"):
        import_module(module)


async def test_pymongo_fails_when_update_returns_no_record() -> None:
    client = MagicMock(spec=AsyncMongoClient)
    collection = client["maxo_fsm"]["states_and_data"]
    collection.find_one_and_update = AsyncMock(return_value=None)
    state = FSMContext(PyMongoStorage(client), make_key())

    with pytest.raises(RuntimeError, match="updated FSM record"):
        await state.update_data(city="Москва")
