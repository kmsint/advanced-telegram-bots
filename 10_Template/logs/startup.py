import logging
import sys

import orjson
import structlog

from logs.config import LoggingConfig, LogsRenderer


def startup(config: LoggingConfig) -> None:
    """Route both structlog and standard logging (aiogram, faststream, sqlalchemy) to stdout in one format."""
    shared_processors: list[structlog.typing.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt=config.time_format, utc=config.utc),
        structlog.processors.StackInfoRenderer(),
    ]
    if config.call_site:
        shared_processors.append(
            structlog.processors.CallsiteParameterAdder(
                {
                    structlog.processors.CallsiteParameter.FILENAME,
                    structlog.processors.CallsiteParameter.LINENO,
                },
            ),
        )

    if config.renderer == LogsRenderer.json:
        renderer: structlog.typing.Processor = structlog.processors.JSONRenderer(
            serializer=lambda data, **_: orjson.dumps(data, default=str).decode(),
        )
        shared_processors.append(structlog.processors.format_exc_info)
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=sys.stdout.isatty())

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=shared_processors,
            processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, renderer],
        ),
    )
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(config.level.upper())

    structlog.configure(
        processors=[*shared_processors, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
