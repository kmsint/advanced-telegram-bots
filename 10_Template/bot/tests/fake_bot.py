import io
from datetime import datetime

from aiogram import Bot
from aiogram.methods import TelegramMethod
from aiogram.types import Chat, Message, User


class FakeBot(Bot):
    """A Bot that records every Bot API call instead of sending it and serves one photo for download."""

    def __init__(self, photo: bytes = b'') -> None:
        super().__init__('42:TEST')
        self.calls: list[TelegramMethod] = []
        self.photo = photo
        self._message_id = 1000

    async def __call__(self, method: TelegramMethod, request_timeout: int | None = None):
        self.calls.append(method)
        name = type(method).__name__
        if name == 'GetMe':
            return User(id=42, is_bot=True, first_name='Test', username='test_bot')
        if method.__returning__ is bool:
            return True
        self._message_id += 1
        return Message(
            message_id=getattr(method, 'message_id', None) or self._message_id,
            date=datetime.now(),
            chat=Chat(id=method.chat_id, type='private'),
            text=getattr(method, 'text', None),
        )

    async def download(self, file, destination=None, **kwargs):
        destination = destination or io.BytesIO()
        destination.write(self.photo)
        return destination

    def texts(self) -> list[str]:
        return [method.text for method in self.calls if getattr(method, 'text', None)]
