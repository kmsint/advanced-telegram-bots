import structlog
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from faststream.nats import NatsBroker

from bot.config import BotConfig
from bot.handling import schema
from bot.nats_storage import NATSFSMStorage
from bot.watermark_results import create_results_router
from database import create_session_maker
from I18N import i18n_factory

logger = structlog.get_logger(__name__)


def bot_factory(config: BotConfig) -> Bot:
    session = None
    if config.api_server:  # a local Bot API server instead of api.telegram.org
        session = AiohttpSession(api=TelegramAPIServer.from_base(config.api_server))
    return Bot(config.token.get_secret_value(), session=session)


async def main(config) -> None:
    session_maker = create_session_maker(config.db)
    translator_hub = i18n_factory()
    bot = bot_factory(config.bot)

    # -1: keep reconnecting until NATS is back (the default gives up after 60 attempts)
    broker = NatsBroker(config.nats.address, max_reconnect_attempts=-1)
    broker.include_router(create_results_router(bot, translator_hub, session_maker))
    await broker.start()
    try:
        # The buckets are created by nats-migrate; the bot only opens them
        storage = NATSFSMStorage(
            kv_states=await broker.key_value(config.bot.fsm.states_bucket, declare=False),
            kv_data=await broker.key_value(config.bot.fsm.data_bucket, declare=False),
        )
        dp = schema.assemble(Dispatcher(storage=storage))
        me = await bot.me()
        logger.info('Bot is starting', username=me.username)
        # start_polling stops on SIGINT/SIGTERM (Ctrl+C, docker stop) and returns here
        await dp.start_polling(
            bot,
            _translator_hub=translator_hub,
            _db_session_maker=session_maker,
            broker=broker,
        )
    finally:
        await broker.stop()
        await bot.session.close()
        logger.info('Bot stopped')
