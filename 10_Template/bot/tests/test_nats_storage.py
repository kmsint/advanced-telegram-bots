import re
import uuid

from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.base import StorageKey

from bot.nats_storage import NATSFSMStorage
from bot.nats_storage.entry import _escape
from bot.tests.conftest import needs_services

pytestmark = needs_services


def test_escape_keeps_segments_valid_and_distinct():
    segments = ['', 'default', 'stack', 'a.b', 'a=2Eb', 'a/b', 'a b', 'ключ', '=']
    escaped = [_escape(segment) for segment in segments]
    assert len(set(escaped)) == len(segments)
    assert all(re.fullmatch(r'[-_=a-zA-Z0-9]+', item) for item in escaped)
    assert _escape('default') == 'default'


class Form(StatesGroup):
    name = State()


def new_key(**kwargs) -> StorageKey:
    return StorageKey(bot_id=42, chat_id=uuid.uuid4().int % 10**9, user_id=7, **kwargs)


async def make_storage(broker, config) -> NATSFSMStorage:
    return NATSFSMStorage(
        await broker.key_value(config.bot.fsm.states_bucket, declare=False),
        await broker.key_value(config.bot.fsm.data_bucket, declare=False),
    )


async def test_state_round_trip(broker, config):
    storage = await make_storage(broker, config)
    key = new_key()
    assert await storage.get_state(key) is None
    await storage.set_state(key, Form.name)
    assert await storage.get_state(key) == 'Form:name'
    await storage.set_state(key, None)
    assert await storage.get_state(key) is None


async def test_data_round_trip(broker, config):
    storage = await make_storage(broker, config)
    key = new_key()
    assert await storage.get_data(key) == {}
    await storage.set_data(key, {'name': 'Анна', 'age': 30})
    assert await storage.get_data(key) == {'name': 'Анна', 'age': 30}
    await storage.set_data(key, {})
    assert await storage.get_data(key) == {}


async def test_keys_do_not_collide(broker, config):
    storage = await make_storage(broker, config)
    key = new_key()
    other = new_key(destiny='aiogd:stack:')  # aiogram-dialog's default stack: an empty stack id
    thread = StorageKey(bot_id=key.bot_id, chat_id=key.chat_id, user_id=key.user_id, thread_id=5)
    await storage.set_data(key, {'who': 'default'})
    await storage.set_data(other, {'who': 'dialog'})
    await storage.set_data(thread, {'who': 'thread'})
    assert await storage.get_data(key) == {'who': 'default'}
    assert await storage.get_data(other) == {'who': 'dialog'}
    assert await storage.get_data(thread) == {'who': 'thread'}
