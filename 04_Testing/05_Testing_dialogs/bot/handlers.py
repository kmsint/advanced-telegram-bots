from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram_dialog import DialogManager, StartMode

from bot.dialogs import OrderSG

router = Router()


@router.message(Command("order"))
async def cmd_order(message: Message, dialog_manager: DialogManager):
    await dialog_manager.start(OrderSG.size, mode=StartMode.RESET_STACK)
