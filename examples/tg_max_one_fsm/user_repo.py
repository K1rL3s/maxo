import uuid
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import aiosqlite

from .ids import DbId, MaxId, SharedId, TgId


class ExternalType(Enum):
    TG = "TG"
    MAX = "MAX"


@dataclass(slots=True)
class DbUser:
    id: DbId
    external_id: TgId | MaxId
    external_type: ExternalType
    shared_id: SharedId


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

    async def get_or_create_user(
        self,
        external_id: TgId | MaxId,
        external_type: ExternalType,
    ) -> DbUser:
        async with aiosqlite.connect(self.db_path) as db:
            identity = (external_id, external_type.value)
            query = (
                "SELECT id, shared_id FROM users "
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

            db_id, shared_id = row
            return DbUser(
                id=DbId(db_id),
                external_id=external_id,
                external_type=external_type,
                shared_id=SharedId(int(shared_id)),
            )

    async def link_accounts(
        self,
        current_user: DbUser,
        shared_id_to_link: SharedId,
    ) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                UPDATE users SET shared_id = :target
                WHERE shared_id = :source
                AND EXISTS (SELECT 1 FROM users WHERE shared_id = :target)
                """,
                {
                    "source": str(current_user.shared_id),
                    "target": str(shared_id_to_link),
                },
            )
            await db.commit()
            return bool(cursor.rowcount)

    async def get_user_by_shared_id(self, shared_id: SharedId) -> list[DbUser]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                (
                    "SELECT id, external_id, external_type, shared_id FROM users "
                    "WHERE shared_id = ?"
                ),
                (str(shared_id),),
            )
            rows = await cursor.fetchall()
            return [
                DbUser(
                    id=DbId(row[0]),
                    external_id=row[1],
                    external_type=ExternalType(row[2]),
                    shared_id=SharedId(int(row[3])),
                )
                for row in rows
            ]
