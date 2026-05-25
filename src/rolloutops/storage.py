"""SQLite storage for prompt and rollout metadata."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .models import RolloutRecord


SCHEMA = """
CREATE TABLE IF NOT EXISTS prompts (
    prompt_index INTEGER PRIMARY KEY,
    prompt TEXT NOT NULL,
    difficulty TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT '',
    tech_stack TEXT NOT NULL DEFAULT '',
    module_tags TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS rollouts (
    rollout_id TEXT PRIMARY KEY,
    prompt_index INTEGER NOT NULL,
    rollout_index INTEGER NOT NULL,
    model_name TEXT NOT NULL,
    session_id TEXT NOT NULL,
    score INTEGER NOT NULL CHECK(score IN (0, 1, 2)),
    score_reason TEXT NOT NULL,
    patch_path TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(prompt_index) REFERENCES prompts(prompt_index)
);
"""


class RolloutStore:
    """Tiny repository layer around sqlite3."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)

    def init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(SCHEMA)

    def upsert_prompt(
        self,
        prompt_index: int,
        prompt: str,
        difficulty: str = "",
        category: str = "",
        tech_stack: str = "",
        module_tags: str = "",
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO prompts(prompt_index, prompt, difficulty, category, tech_stack, module_tags)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(prompt_index) DO UPDATE SET
                    prompt = excluded.prompt,
                    difficulty = excluded.difficulty,
                    category = excluded.category,
                    tech_stack = excluded.tech_stack,
                    module_tags = excluded.module_tags
                """,
                (prompt_index, prompt, difficulty, category, tech_stack, module_tags),
            )

    def add_rollout(self, record: RolloutRecord) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO rollouts(
                    rollout_id, prompt_index, rollout_index, model_name, session_id,
                    score, score_reason, patch_path, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.rollout_id,
                    record.prompt_index,
                    record.rollout_index,
                    record.model_name,
                    record.session_id,
                    record.score,
                    record.score_reason,
                    record.patch_path,
                    record.notes,
                ),
            )

    def list_rollouts(self) -> list[RolloutRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT rollout_id, prompt_index, rollout_index, model_name, session_id,
                       score, score_reason, patch_path, notes
                FROM rollouts
                ORDER BY prompt_index, rollout_index
                """
            ).fetchall()
        return [RolloutRecord(**dict(row)) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection
