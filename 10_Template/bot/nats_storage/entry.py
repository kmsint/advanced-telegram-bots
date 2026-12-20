import string
from collections.abc import Callable
from typing import Any

import orjson
from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, StateType, StorageKey
from nats.js.errors import KeyNotFoundError
from nats.js.kv import KeyValue

_PLAIN = frozenset(string.ascii_letters + string.digits + '-_')


def _escape(segment: str) -> str:
    """Make one segment of a NATS KV key.

    NATS allows only letters, digits and '-_=/.' in keys and no empty tokens between dots,
    so every other character ('=', '.' and '/' included) becomes =XX (its UTF-8 bytes in hex)
    and an empty segment becomes a lone '='. Distinct segments stay distinct.
    """
    if not segment:
        return '='
    return ''.join(ch if ch in _PLAIN else ''.join(f'={byte:02X}' for byte in ch.encode()) for ch in segment)


class NATSFSMStorage(BaseStorage):
    """aiogram FSM storage in two NATS KV buckets: one for states, one for data."""

    def __init__(
        self,
        kv_states: KeyValue,
        kv_data: KeyValue,
        serializer: Callable[[Any], bytes] = orjson.dumps,
        deserializer: Callable[[bytes], Any] = orjson.loads,
    ) -> None:
        self.kv_states = kv_states
        self.kv_data = kv_data
        self.serializer = serializer
        self.deserializer = deserializer

    @staticmethod
    def _key(key: StorageKey) -> str:
        parts = [key.bot_id, key.chat_id, key.user_id]
        if key.thread_id:
            parts.append(key.thread_id)
        if key.business_connection_id:
            parts.append(_escape(key.business_connection_id))
        # aiogram-dialog uses destinies like 'aiogd:stack:' (the default stack id is empty)
        parts.extend(_escape(segment) for segment in key.destiny.split(':'))
        return '.'.join(str(part) for part in parts)

    async def set_state(self, key: StorageKey, state: StateType = None) -> None:
        state = state.state if isinstance(state, State) else state
        if state is None:
            await self._delete(self.kv_states, key)
        else:
            await self.kv_states.put(self._key(key), self.serializer(state))

    async def get_state(self, key: StorageKey) -> str | None:
        return await self._get(self.kv_states, key, default=None)

    async def set_data(self, key: StorageKey, data: dict[str, Any]) -> None:
        if data:
            await self.kv_data.put(self._key(key), self.serializer(data))
        else:
            await self._delete(self.kv_data, key)

    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        return await self._get(self.kv_data, key, default={})

    async def close(self) -> None:
        # The NATS connection belongs to the caller (the FastStream broker), not to the storage
        pass

    async def _get(self, kv: KeyValue, key: StorageKey, default: Any) -> Any:
        try:
            entry = await kv.get(self._key(key))
        except KeyNotFoundError:  # also raised for deleted keys
            return default
        return self.deserializer(entry.value) if entry.value else default

    async def _delete(self, kv: KeyValue, key: StorageKey) -> None:
        try:
            await kv.delete(self._key(key))
        except KeyNotFoundError:
            pass
