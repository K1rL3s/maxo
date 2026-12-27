import uuid
from enum import Enum
from pathlib import Path

import aiosqlite

from .ids import MaxId, SharedId, TgId


class ExternalType(Enum):
    TG = "TG"
    MAX = "MAX"


class UserRepo:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    async def create_table(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    external_id BIGINT,
                    external_type TEXT,
                    shared_id TEXT,
                    UNIQUE(external_id, external_type)
                )
                """,
            )
            await db.commit()

    async def get_or_create_shared_id(
        self,
        external_id: TgId | MaxId,
        external_type: ExternalType,
    ) -> SharedId:
        async with aiosqlite.connect(self.db_path) as db:
            identity = (external_id, external_type.value)
            query = (
                "SELECT shared_id FROM users "
                "WHERE external_id = ? AND external_type = ?"
            )
            cursor = await db.execute(query, identity)
            row = await cursor.fetchone()
            if row is None:
                await db.execute(
                    """
                    INSERT INTO users (external_id, external_type, shared_id)
                    VALUES (?, ?, ?)
                    ON CONFLICT(external_id, external_type) DO NOTHING
                    """,
                    (*identity, str(uuid.uuid4().int)),
                )
                await db.commit()
                (row,) = await db.execute_fetchall(query, identity)

            return SharedId(int(row[0]))

    async def link_accounts(
        self,
        source: SharedId,
        target: SharedId,
    ) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                UPDATE users SET shared_id = :target
                WHERE shared_id = :source
                AND EXISTS (SELECT 1 FROM users WHERE shared_id = :target)
                """,
                {"source": str(source), "target": str(target)},
            )
            await db.commit()
            return bool(cursor.rowcount)
