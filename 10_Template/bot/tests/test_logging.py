"""Every log line of an update, aiogram's own "is handled" line included, carries update_id and user_id."""
import logging
from datetime import datetime

import orjson
import structlog
from aiogram import Dispatcher
from aiogram.types import Chat, Message, Update, User

from bot.handling.middlewares import LoggingMiddleware
from bot.tests.fake_bot import FakeBot
from logs.config import LoggingConfig, LogsRenderer
from logs.startup import startup


async def test_update_lines_carry_update_and_user_ids(capsys):
    root = logging.getLogger()
    saved_handlers, saved_level = root.handlers[:], root.level
    startup(LoggingConfig(renderer=LogsRenderer.json))
    try:
        dp = Dispatcher()
        dp.update.outer_middleware(LoggingMiddleware())

        @dp.message()
        async def handler(message: Message) -> None:
            structlog.get_logger('test.handler').info('Inside handler')

        user = User(id=777, is_bot=False, first_name='Anna')
        update = Update(
            update_id=123456,
            message=Message(message_id=1, date=datetime.now(), chat=Chat(id=777, type='private'), from_user=user, text='hi'),
        )
        await dp.feed_update(FakeBot(), update)
    finally:
        root.handlers, root.level = saved_handlers, saved_level
        structlog.contextvars.clear_contextvars()

    lines = [orjson.loads(line) for line in capsys.readouterr().out.splitlines() if line.startswith('{')]
    by_logger = {line['logger']: line for line in lines}
    assert set(by_logger) >= {'test.handler', 'bot.handling.middlewares.logging', 'aiogram.event'}
    for line in by_logger.values():
        assert (line['update_id'], line['user_id']) == (123456, 777), line
    assert 'duration_ms' in by_logger['bot.handling.middlewares.logging']
    assert by_logger['aiogram.event']['event'].startswith('Update id=123456 is handled')
