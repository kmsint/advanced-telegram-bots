import io
import uuid

import structlog
from aiogram import Bot
from aiogram.enums import ContentType
from aiogram.types import Message
from aiogram_dialog import Dialog, DialogManager, ShowMode, Window
from aiogram_dialog.widgets.input import ManagedTextInput, MessageInput, TextInput
from aiogram_dialog.widgets.kbd import Next
from faststream.nats import NatsBroker
from fluentogram import TranslatorRunner

from bot.handling.states import Watermark
from bot.handling.widgets import I18nFormat
from bot.payload import IMAGES_BUCKET, STREAM, TASKS_SUBJECT, WatermarkTask

logger = structlog.get_logger(__name__)

MAX_WATERMARK_LENGTH = 50


def watermark_check(text: str) -> str:
    text = text.strip()
    if not 0 < len(text) <= MAX_WATERMARK_LENGTH:
        raise ValueError(f'Watermark must be 1..{MAX_WATERMARK_LENGTH} characters')
    return text


async def watermark_error(
    message: Message, widget: ManagedTextInput, manager: DialogManager, error: ValueError,
) -> None:
    i18n: TranslatorRunner = manager.middleware_data['i18n']
    await message.answer(i18n.watermark.too.long(max_length=MAX_WATERMARK_LENGTH))


async def photo_handler(message: Message, widget: MessageInput, manager: DialogManager) -> None:
    broker: NatsBroker = manager.middleware_data['broker']
    bot: Bot = manager.middleware_data['bot']
    i18n: TranslatorRunner = manager.middleware_data['i18n']

    task_id = uuid.uuid4()
    task = WatermarkTask(
        task_id=task_id,
        chat_id=message.chat.id,
        watermark=manager.find('watermark').get_value(),
        image_key=f'in-{task_id}',
    )

    # The photo goes to the object store first, the task second: the worker never sees a task without a photo
    photo = io.BytesIO()
    await bot.download(message.photo[-1], destination=photo)  # [-1] is the largest size
    images = await broker.object_storage(IMAGES_BUCKET, declare=False)
    await images.put(task.image_key, photo.getvalue())
    await broker.publish(task, TASKS_SUBJECT, stream=STREAM)
    logger.info('Watermark task sent', task_id=str(task.task_id))

    await message.answer(i18n.photo.accepted())
    await manager.done(show_mode=ShowMode.NO_UPDATE)


dialog = Dialog(
    Window(
        I18nFormat('enter-watermark'),
        TextInput(id='watermark', type_factory=watermark_check, on_success=Next(), on_error=watermark_error),
        state=Watermark.enter_text,
    ),
    Window(
        I18nFormat('enter-image'),
        MessageInput(photo_handler, content_types=[ContentType.PHOTO]),
        state=Watermark.enter_photo,
    ),
)
