from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict


class LogsRenderer(StrEnum):
    text = 'text'  # coloured, for a developer's terminal
    json = 'json'  # one JSON object per line, for log collectors in production


class LoggingConfig(BaseModel):
    model_config = ConfigDict(extra='forbid')

    level: Literal['debug', 'info', 'warning', 'error', 'critical'] = 'info'
    utc: bool = True
    time_format: str = 'iso'
    call_site: bool = False
    renderer: LogsRenderer = LogsRenderer.text
