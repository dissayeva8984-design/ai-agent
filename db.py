"""
Database connection management.

We keep a single asyncpg connection *pool* for the whole app.
A pool reuses a handful of connections instead of opening a new one per
request, which is essential for performance under load.

Lifecycle:
  - init_db()   -> called on FastAPI startup, creates the pool + schema
  - get_pool()  -> used by the repository to borrow a connection
  - close_db()  -> called on FastAPI shutdown
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import asyncpg

from app.config import get_settings

_pool: Optional[asyncpg.Pool] = None

_SCHEMA_PATH = Path(__file__).parent / "schema.sql"


async def init_db() -> None:
    """Create the connection pool and make sure the schema exists."""
    global _pool
    if _pool is not None:
        return

    settings = get_settings()
    _pool = await asyncpg.create_pool(
        dsn=settings.database_url,
        min_size=1,
        max_size=10,
        command_timeout=30,
    )

    # Apply schema.sql (idempotent thanks to IF NOT EXISTS).
    schema_sql = _SCHEMA_PATH.read_text(encoding="utf-8")
    async with _pool.acquire() as conn:
        await conn.execute(schema_sql)


def get_pool() -> asyncpg.Pool:
    """Return the active pool, or raise if the app forgot to init it."""
    if _pool is None:
        raise RuntimeError("Database pool is not initialised. Call init_db() first.")
    return _pool


async def close_db() -> None:
    """Gracefully close all pooled connections on shutdown."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
