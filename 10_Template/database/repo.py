from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User


async def upsert_user(session: AsyncSession, telegram_id: int, language_code: str | None) -> None:
    statement = insert(User).values(telegram_id=telegram_id, language_code=language_code)
    statement = statement.on_conflict_do_update(
        index_elements=[User.telegram_id],
        set_={'language_code': language_code, 'last_seen_at': func.now()},
    )
    await session.execute(statement)


async def get_user(session: AsyncSession, telegram_id: int) -> User | None:
    return await session.get(User, telegram_id)
