from aiogram import Dispatcher, F
from aiogram.enums import ChatType
from aiogram_dialog import setup_dialogs

from bot.handling import dialogs
from bot.handling.handlers import get_user_router, start_router
from bot.handling.middlewares import DatabaseMiddleware, LoggingMiddleware, TranslatorRunnerMiddleware


def assemble(dp: Dispatcher) -> Dispatcher:
    """Wires routers, dialogs and middlewares into the dispatcher."""
    # Outer middlewares run for every update before any filter, in this order
    dp.update.outer_middleware(LoggingMiddleware())
    dp.update.outer_middleware(TranslatorRunnerMiddleware())
    dp.update.outer_middleware(DatabaseMiddleware())

    # The bot works in private chats only
    dp.message.filter(F.chat.type == ChatType.PRIVATE)

    dp.include_routers(start_router, get_user_router, dialogs.watermark)
    setup_dialogs(dp)
    return dp
