"""The whole bot side of the flow against real NATS and PostgreSQL: dialog -> task -> report -> photo."""
import asyncio
import uuid
from datetime import datetime

from aiogram import Dispatcher
from aiogram.methods import SendMessage, SendPhoto
from aiogram.types import Chat, Message, PhotoSize, Update, User
from nats.js.api import DeliverPolicy

from bot.handling import schema
from bot.nats_storage import NATSFSMStorage
from bot.payload import DONE_SUBJECT, IMAGES_BUCKET, STREAM, TASKS_SUBJECT, WatermarkDone, WatermarkTask
from bot.tests.conftest import needs_services
from bot.tests.fake_bot import FakeBot
from bot.watermark_results import create_results_router
from database import create_session_maker
from database.repo import get_user
from I18N import i18n_factory

pytestmark = needs_services

FAILED = 'Не получилось обработать фото, попробуйте другое'


def png() -> bytes:
    return b'\x89PNG fake photo bytes: the bot passes them on without looking inside'


class Client:
    def __init__(self, dp: Dispatcher, bot: FakeBot, user_id: int, language_code: str) -> None:
        self.dp, self.bot = dp, bot
        self.user = User(id=user_id, is_bot=False, first_name='Anna', language_code=language_code)
        self.chat = Chat(id=user_id, type='private')
        self.update_id = 0

    async def send(self, text: str | None = None, photo: bool = False) -> None:
        self.update_id += 1
        message = Message(
            message_id=self.update_id,
            date=datetime.now(),
            chat=self.chat,
            from_user=self.user,
            text=text,
            photo=[PhotoSize(file_id='photo', file_unique_id='photo', width=64, height=48)] if photo else None,
        )
        await self.dp.feed_update(
            self.bot,
            Update(update_id=self.update_id, message=message),
            _translator_hub=self.hub,
            _db_session_maker=self.session_maker,
            broker=self.broker,
        )


async def test_watermark_flow(config, broker):
    user_id = uuid.uuid4().int % 10**9
    bot = FakeBot(photo=png())
    session_maker = create_session_maker(config.db)
    hub = i18n_factory()
    # The real storage: aiogram-dialog's keys must pass NATS key validation
    storage = NATSFSMStorage(
        await broker.key_value(config.bot.fsm.states_bucket, declare=False),
        await broker.key_value(config.bot.fsm.data_bucket, declare=False),
    )
    dp = schema.assemble(Dispatcher(storage=storage))
    client = Client(dp, bot, user_id, 'ru')
    client.hub, client.session_maker, client.broker = hub, session_maker, broker
    js = broker._connection.jetstream()
    tasks = await js.subscribe(TASKS_SUBJECT, deliver_policy=DeliverPolicy.NEW)

    await client.send('/start')
    assert bot.texts()[-1] == 'Пришлите текст водяного знака'
    async with session_maker() as session:
        assert (await get_user(session, user_id)).language_code == 'ru'

    await client.send('x' * 51)
    # The error message, then the dialog asks again
    assert bot.texts()[-2:] == [
        'Текст должен быть длиной от 1 до \u206850\u2069 символов, попробуйте ещё раз',
        'Пришлите текст водяного знака',
    ]

    await client.send('Hello')
    assert bot.texts()[-1] == 'Теперь пришлите фото'

    await client.send(photo=True)
    assert bot.texts()[-1] == 'Накладываю водяной знак на фото…'
    while True:
        message = await tasks.next_msg(timeout=5)
        task = WatermarkTask.model_validate_json(message.data)
        if task.chat_id == user_id:
            break
    assert task.watermark == 'Hello'
    images = await broker.object_storage(IMAGES_BUCKET, declare=False)
    assert (await images.get(task.image_key)).data == png()

    # The worker's part, done by hand: put a result and report it
    await images.put(f'out-{task.task_id}', b'processed')
    await broker.publish(
        WatermarkDone(task_id=task.task_id, chat_id=user_id, ok=True, result_key=f'out-{task.task_id}'),
        DONE_SUBJECT,
        stream=STREAM,
    )
    # And a task the worker could not do
    failed_id = uuid.uuid4()
    await broker.publish(
        WatermarkDone(task_id=failed_id, chat_id=user_id, ok=False, error='cannot identify image file'),
        DONE_SUBJECT,
        stream=STREAM,
    )
    results = create_results_router(bot, hub, session_maker)
    broker.include_router(results)
    await broker.start()
    for _ in range(50):
        photos = [call for call in bot.calls if isinstance(call, SendPhoto) and call.chat_id == user_id]
        if photos:
            break
        await asyncio.sleep(0.1)
    assert photos and photos[0].caption == 'Готово! Отправьте /start, чтобы сделать ещё одно'
    assert not [m for m in await images.list() if m.name.endswith(str(task.task_id)) and not m.deleted]
    for _ in range(50):
        if bot.texts()[-1] == FAILED:
            break
        await asyncio.sleep(0.1)
    assert bot.texts()[-1] == FAILED

    await client.send('/get_info')
    assert bot.texts()[-1].startswith('Вы пользуетесь ботом с')
    assert not [call for call in bot.calls if isinstance(call, SendMessage) and 'Traceback' in call.text]
