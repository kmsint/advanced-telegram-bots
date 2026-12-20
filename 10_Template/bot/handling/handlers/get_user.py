from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from fluentogram import TranslatorRunner
from sqlalchemy.ext.asyncio import AsyncSession

from database.repo import get_user

get_user_router = Router()


@get_user_router.message(Command('get_info'))
async def get_user_handler(message: Message, i18n: TranslatorRunner, db: AsyncSession) -> None:
    user = await get_user(db, message.from_user.id)
    if user is None:
        await message.answer(i18n.user.unknown())
    else:
        await message.answer(i18n.user.info(created_at=user.created_at))
