import pytest
from aiogram import Dispatcher
from aiogram.test import detach_router
from aiogram_dialog import setup_dialogs
from aiogram_dialog.test_tools import BotClient, MockMessageManager
from aiogram_dialog.test_tools.keyboard import InlineButtonTextLocator
from aiogram_dialog.test_tools.memory_storage import JsonMemoryStorage

from bot.dialogs import order_dialog
from bot.handlers import router


@pytest.fixture
def message_manager() -> MockMessageManager:
    # Вместо отправки в Telegram запоминает все сообщения и клавиатуры диалогов
    return MockMessageManager()


@pytest.fixture
def client(message_manager: MockMessageManager) -> BotClient:
    # JsonMemoryStorage вдобавок проверяет, что данные диалога сериализуются в JSON,
    # как этого потребует Redis или NATS
    dp = Dispatcher(storage=JsonMemoryStorage())
    # Роутер и диалог созданы на уровне модуля, а диспетчер в каждом тесте новый:
    # detach_router разрешает подключить их ещё раз
    dp.include_routers(detach_router(router), detach_router(order_dialog))
    setup_dialogs(dp, message_manager=message_manager)
    return BotClient(dp)


@pytest.mark.asyncio
async def test_order_flow(client: BotClient, message_manager: MockMessageManager):
    await client.send("/order")
    first = message_manager.one_message()
    assert first.text == "Какую пиццу хотите?"

    message_manager.reset_history()
    await client.click(first, InlineButtonTextLocator("Большую"))
    assert message_manager.one_message().text == "Как вас зовут?"

    message_manager.reset_history()
    await client.send("Иван")
    assert message_manager.one_message().text == "Иван, готовим вам большую пиццу!"


@pytest.mark.asyncio
async def test_cancel_closes_dialog(client: BotClient, message_manager: MockMessageManager):
    await client.send("/order")
    first = message_manager.one_message()

    message_manager.reset_history()
    await client.click(first, InlineButtonTextLocator("Отмена"))
    # Диалог закрылся: aiogram-dialog убрал клавиатуру с его сообщения
    closed = message_manager.one_message()
    assert closed.message_id == first.message_id
    assert closed.reply_markup is None
