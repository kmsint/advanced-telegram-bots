import structlog
from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError
from aiogram.types import BufferedInputFile
from faststream import AckPolicy
from faststream.nats import JStream, NatsRouter, PullSub
from faststream.nats.annotations import NatsBroker
from fluentogram import TranslatorHub
from nats.js.api import ConsumerConfig
from nats.js.errors import ObjectNotFoundError
from nats.js.object_store import ObjectStore
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.payload import DONE_SUBJECT, IMAGES_BUCKET, STREAM, WatermarkDone
from database.repo import get_user

logger = structlog.get_logger(__name__)


def create_results_router(
    bot: Bot,
    translator_hub: TranslatorHub,
    session_maker: async_sessionmaker[AsyncSession],
) -> NatsRouter:
    """Subscriber for the worker's reports: sends the user the photo or an error message."""
    router = NatsRouter()

    @router.subscriber(
        DONE_SUBJECT,
        stream=JStream(name=STREAM, declare=False),
        durable='bot',  # several bot replicas share the reports, each report is handled once
        pull_sub=PullSub(batch_size=10),
        # A Telegram or NATS hiccup: NATS redelivers the report, at most 5 times
        ack_policy=AckPolicy.NACK_ON_ERROR,
        config=ConsumerConfig(max_deliver=5, ack_wait=60),
    )
    async def handle_done(done: WatermarkDone, broker: NatsBroker) -> None:
        # The report has no language: take it from the user's record, saved on /start
        async with session_maker() as session:
            user = await get_user(session, done.chat_id)
        i18n = translator_hub.get_translator_by_locale(user.language_code if user else None)
        images = await broker.object_storage(IMAGES_BUCKET, declare=False)
        photo = None
        if done.ok:
            try:
                photo = (await images.get(done.result_key)).data
            except ObjectNotFoundError:  # expired: the bucket keeps photos for a day
                logger.warning('Result photo is gone', task_id=str(done.task_id))
        try:
            if photo is not None:
                await bot.send_photo(
                    done.chat_id,
                    BufferedInputFile(photo, filename=f'{done.task_id}.jpg'),
                    caption=i18n.watermark.done(),
                )
            else:
                await bot.send_message(done.chat_id, i18n.watermark.failed())
        except TelegramForbiddenError:
            logger.info('User blocked the bot, report dropped', chat_id=done.chat_id)
        for key in (f'in-{done.task_id}', done.result_key):
            if key:
                await _delete_quietly(images, key)
        logger.info('Watermark result delivered', task_id=str(done.task_id), ok=photo is not None)

    return router


async def _delete_quietly(images: ObjectStore, key: str) -> None:
    try:
        await images.delete(key)
    except ObjectNotFoundError:
        pass
