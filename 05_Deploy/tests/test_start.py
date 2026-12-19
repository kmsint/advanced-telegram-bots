import pytest
from aiogram import Dispatcher
from aiogram.methods import SendMessage
from aiogram.test import detach_router

from bot.handlers import get_routers


@pytest.fixture
def bot_dispatcher():
    dp = Dispatcher()
    routers = get_routers()
    dp.include_routers(*routers)
    yield dp
    # Роутеры объявлены на уровне модуля: без отвязки следующий тест не сможет их подключить
    for router in routers:
        detach_router(router)


@pytest.mark.asyncio
async def test_start_counts_presses(bot_env, bot_user):
    await bot_user.send("/start")
    assert bot_env.calls.last(SendMessage).text == "Привет! Продолжай нажимать /start, а я буду считать."

    await bot_user.send("/start")
    assert bot_env.calls.last(SendMessage).text == "Количество нажатий /start: 1. Давай ещё!"

    await bot_user.send("/start")
    assert bot_env.calls.last(SendMessage).text == "Количество нажатий /start: 2. Давай ещё!"
