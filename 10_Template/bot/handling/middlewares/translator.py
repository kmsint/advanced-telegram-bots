from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User
from fluentogram import TranslatorHub


class TranslatorRunnerMiddleware(BaseMiddleware):
    """Puts a TranslatorRunner for the user's language into handler data as `i18n`."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        hub: TranslatorHub = data['_translator_hub']
        user: User | None = data.get('event_from_user')
        data['i18n'] = hub.get_translator_by_locale(user.language_code if user else None)
        return await handler(event, data)
