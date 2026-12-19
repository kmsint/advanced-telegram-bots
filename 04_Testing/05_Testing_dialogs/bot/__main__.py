import asyncio

from aiogram import Bot, Dispatcher
from aiogram_dialog import setup_dialogs

from bot.config_reader import parse_settings
from bot.dialogs import order_dialog
from bot.handlers import router


async def main():
    settings = parse_settings()

    dp = Dispatcher()
    dp.include_routers(router, order_dialog)
    setup_dialogs(dp)

    bot = Bot(token=settings.bot_token.get_secret_value())

    print("Starting polling...")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
