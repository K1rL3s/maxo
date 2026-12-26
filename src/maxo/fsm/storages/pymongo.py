try:
    from pymongo import AsyncMongoClient, ReturnDocument
except ImportError as error:
    error.add_note("* Please run `pip install maxo[pymongo]`")
    raise

from collections.abc import MutableMapping
from typing import Any, Self

from maxo.fsm.key_builder import (
    BaseKeyBuilder,
    DefaultKeyBuilder,
    StorageKey,
    StorageKeyType,
)
from maxo.fsm.state import State
from maxo.fsm.storages.base import BaseStorage


class PyMongoStorage(BaseStorage):
    __slots__ = ("client", "collection", "key_builder")

    def __init__(
        self,
        client: AsyncMongoClient[dict[str, Any]],
        key_builder: BaseKeyBuilder | None = None,
        db_name: str = "maxo_fsm",
        collection_name: str = "states_and_data",
    ) -> None:
        self.client = client
        self.collection = client[db_name][collection_name]
        self.key_builder = DefaultKeyBuilder() if key_builder is None else key_builder

    async def set_state(self, key: StorageKey, state: State | None = None) -> None:
        query = {"_id": self.key_builder.build(key, StorageKeyType.STATE)}
        value = state.state if state is not None else None
        if value is None:
            await self.collection.delete_one(query)
        else:
            await self.collection.update_one(
                query,
                {"$set": {"state": value}},
                upsert=True,
            )

    async def get_state(self, key: StorageKey) -> str | None:
        query = {"_id": self.key_builder.build(key, StorageKeyType.STATE)}
        document = await self.collection.find_one(query)
        return None if document is None else document["state"]

    async def set_data(self, key: StorageKey, data: MutableMapping[str, Any]) -> None:
        query = {"_id": self.key_builder.build(key, StorageKeyType.DATA)}
        if not data:
            await self.collection.delete_one(query)
        else:
            await self.collection.update_one(
                query,
                {"$set": {"data": dict(data)}},
                upsert=True,
            )

    async def get_data(self, key: StorageKey) -> MutableMapping[str, Any]:
        query = {"_id": self.key_builder.build(key, StorageKeyType.DATA)}
        document = await self.collection.find_one(query)
        return {} if document is None else document["data"]

    async def update_data(
        self,
        key: StorageKey,
        data: MutableMapping[str, Any],
    ) -> MutableMapping[str, Any]:
        if not data:
            return await self.get_data(key)
        query = {"_id": self.key_builder.build(key, StorageKeyType.DATA)}
        merged = {"$mergeObjects": ["$data", {"$literal": dict(data)}]}
        document = await self.collection.find_one_and_update(
            query,
            [{"$set": {"data": merged}}],
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        if document is None:
            raise RuntimeError("MongoDB did not return the updated FSM record")
        updated: MutableMapping[str, Any] = document["data"]
        return updated

    async def close(self) -> None:
        await self.client.close()

    @classmethod
    def from_url(
        cls,
        url: str,
        connection_kwargs: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> Self:
        client: AsyncMongoClient[dict[str, Any]] = AsyncMongoClient(
            url,
            **(connection_kwargs or {}),
        )
        return cls(client=client, **kwargs)
