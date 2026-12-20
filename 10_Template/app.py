import asyncio

import structlog

import logs
from bot import bot
from config import parse_config


async def main() -> None:
    config = parse_config()
    logs.startup(config.logging)
    structlog.get_logger(__name__).info('Config parsed, starting the bot')
    await bot(config)


if __name__ == '__main__':
    asyncio.run(main())
