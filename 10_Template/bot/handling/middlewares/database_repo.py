from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


class DatabaseMiddleware(BaseMiddleware):
    """Opens a session per update as `db`, commits when the handler succeeds, rolls back otherwise."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        session_maker: async_sessionmaker[AsyncSession] = data['_db_session_maker']
        async with session_maker() as session:
            data['db'] = session
            result = await handler(event, data)
            await session.commit()  # an exception skips this; leaving the block rolls back
            return result
