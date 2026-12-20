from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from database.config import DatabaseConfig


def create_session_maker(config: DatabaseConfig) -> async_sessionmaker[AsyncSession]:
    engine = create_async_engine(config.url, echo=config.echo, pool_pre_ping=True)
    return async_sessionmaker(engine, expire_on_commit=False)
