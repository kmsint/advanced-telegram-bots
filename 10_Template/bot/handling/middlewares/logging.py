import time
from collections.abc import Awaitable, Callable
from typing import Any

import structlog
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update, User

logger = structlog.get_logger(__name__)


class LoggingMiddleware(BaseMiddleware):
    """Binds the update id and the user id to every log line of the update and logs how it ended."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get('event_from_user')
        # Cleared here, not after the handler: aiogram logs "Update id=… is handled" after the
        # outer middlewares return, and that line should still carry update_id and user_id.
        # Each update runs in its own task (handle_as_tasks), so the fields do not leak.
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            update_id=event.update_id if isinstance(event, Update) else None,
            user_id=user.id if user else None,
        )
        started = time.perf_counter()
        try:
            result = await handler(event, data)
        except Exception:
            logger.exception('Update failed', duration_ms=round((time.perf_counter() - started) * 1000))
            raise  # aiogram's error handlers still see it
        else:
            logger.info('Update handled', duration_ms=round((time.perf_counter() - started) * 1000))
            return result
