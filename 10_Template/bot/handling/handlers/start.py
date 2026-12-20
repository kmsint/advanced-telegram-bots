from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram_dialog import DialogManager, StartMode
from sqlalchemy.ext.asyncio import AsyncSession

from bot.handling.states import Watermark
from database.repo import upsert_user

start_router = Router()


@start_router.message(CommandStart())
async def start_handler(message: Message, dialog_manager: DialogManager, db: AsyncSession) -> None:
    await upsert_user(db, message.from_user.id, message.from_user.language_code)
    await dialog_manager.start(Watermark.enter_text, mode=StartMode.RESET_STACK)
