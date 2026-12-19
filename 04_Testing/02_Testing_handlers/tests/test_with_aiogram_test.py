from datetime import datetime

import pytest
from aiogram import Dispatcher
from aiogram.enums import DiceEmoji
from aiogram.methods import AnswerCallbackQuery, SendDice, SendMessage
from aiogram.test import BotTestEnvironment, UserActor, detach_router
from aiogram.types import Dice, Message

from bot.handlers import get_routers


@pytest.fixture
def bot_dispatcher() -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.include_routers(*(detach_router(r) for r in get_routers()))
    return dispatcher


@pytest.mark.asyncio
async def test_start(bot_env: BotTestEnvironment, bot_user: UserActor):
    await bot_user.send("/start")
    bot_env.assert_handled_by("cmd_start")
    assert bot_user.chat.messages[-1].text == "Привет!"


@pytest.mark.asyncio
async def test_id_button(bot_env: BotTestEnvironment, bot_user: UserActor):
    await bot_user.send("/id")
    await bot_user.click("myid")
    answer = bot_env.calls.last(AnswerCallbackQuery)
    assert answer.text == f"Ваш айди: {bot_user.user.id}"


@pytest.mark.asyncio
@pytest.mark.parametrize("value, expected", [(1, "Успех!"), (2, "В другой раз повезёт!")])
async def test_dice(bot_env: BotTestEnvironment, bot_user: UserActor, value, expected):
    bot_env.on(SendDice).returns(Message(
        message_id=100, date=datetime.now(), chat=bot_user.chat.as_chat(),
        dice=Dice(emoji=DiceEmoji.DICE, value=value),
    ))
    await bot_user.send("/dice")
    assert bot_env.calls.last(SendMessage).text == expected


@pytest.mark.asyncio
async def test_generate_blocked(bot_env: BotTestEnvironment, bot_user: UserActor, monkeypatch):
    async def fast():
        return "тестовый текст"
    monkeypatch.setattr("bot.handlers.generate_handlers.generate_text", fast)
    with bot_env.blocked(bot_user.chat):
        await bot_user.send("/generate")
    bot_env.assert_handled_by("cmd_generate")
    assert bot_env.calls.last(SendMessage).text == "тестовый текст"
    assert bot_user.chat.messages[-1].text == "/generate"
