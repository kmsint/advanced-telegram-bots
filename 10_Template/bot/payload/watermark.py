"""Messages the bot exchanges with the worker.

The worker keeps its own copy of these models (img-converter/contracts.py): services
share the message format, not code. Change both copies together.
"""
from uuid import UUID

from pydantic import BaseModel

TASKS_SUBJECT = 'watermark.tasks'
DONE_SUBJECT = 'watermark.done'
STREAM = 'WATERMARK'
IMAGES_BUCKET = 'watermark-images'


class WatermarkTask(BaseModel):
    task_id: UUID
    chat_id: int
    watermark: str
    image_key: str  # the original photo in the IMAGES_BUCKET object store


class WatermarkDone(BaseModel):
    task_id: UUID
    chat_id: int
    ok: bool
    result_key: str | None = None  # the processed photo, when ok
    error: str | None = None
