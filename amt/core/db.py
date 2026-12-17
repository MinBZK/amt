import logging
import time
from typing import Any

from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from amt.core.config import get_settings
from amt.models.base import Base

logger = logging.getLogger(__name__)

_engine: AsyncEngine | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        settings = get_settings()
        connect_args = {"check_same_thread": False} if settings.APP_DATABASE_SCHEME == "sqlite" else {}

        pool_kwargs: dict[str, Any] = (
            {}
            if settings.APP_DATABASE_SCHEME == "sqlite"
            else {
                "pool_size": settings.APP_DATABASE_POOL_SIZE,
                "max_overflow": settings.APP_DATABASE_POOL_MAX_OVERFLOW,
                "pool_timeout": settings.APP_DATABASE_POOL_TIMEOUT_SECONDS,
                "pool_recycle": settings.APP_DATABASE_POOL_RECYCLE_SECONDS,
                "pool_pre_ping": True,
            }
        )

        _engine = create_async_engine(
            settings.SQLALCHEMY_DATABASE_URI,  # pyright: ignore [reportArgumentType]
            connect_args=connect_args,
            echo=settings.SQLALCHEMY_ECHO,
            **pool_kwargs,
        )
        _track_checkouts(_engine)
    return _engine


def reset_engine() -> None:
    global _engine
    _engine = None
    _checked_out_since.clear()


# Pool settings cannot recover a connection that is checked out and never returned. We record when each connection
# was checked out, so a leak shows up in the metrics and fails the liveness probe, which makes Kubernetes restart
# the pod instead of every request waiting for the pool timeout.
_checked_out_since: dict[int, float] = {}


def _track_checkouts(engine: AsyncEngine) -> None:
    pool = engine.sync_engine.pool

    @event.listens_for(pool, "checkout")
    def on_checkout(dbapi_connection: Any, connection_record: Any, connection_proxy: Any) -> None:  # noqa: ANN401
        _checked_out_since[id(connection_record)] = time.monotonic()

    @event.listens_for(pool, "checkin")
    def on_checkin(dbapi_connection: Any, connection_record: Any) -> None:  # noqa: ANN401
        _checked_out_since.pop(id(connection_record), None)


def oldest_checkout_seconds() -> float:
    """Returns how long the longest held connection has been checked out, 0 when none is."""
    if not _checked_out_since:
        return 0.0
    return time.monotonic() - min(_checked_out_since.values())


def leaked_connections() -> int:
    """Returns the number of connections held longer than any request should take."""
    threshold = get_settings().APP_DATABASE_POOL_LEAK_SECONDS
    now = time.monotonic()
    return sum(1 for since in _checked_out_since.values() if now - since > threshold)


async def check_db() -> None:
    logger.info("Checking database connection")
    async with AsyncSession(get_engine()) as session:
        await session.execute(select(1))

    logger.info("Finish Checking database connection")


async def init_db() -> None:
    logger.info("Initializing database")

    if get_settings().AUTO_CREATE_SCHEMA:  # pragma: no cover
        logger.info("Creating database schema")
        engine = get_engine()
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    logger.info("Finished initializing database")
