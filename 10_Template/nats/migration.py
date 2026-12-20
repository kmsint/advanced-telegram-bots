"""Creates (or updates) every NATS stream and bucket the services use.

Runs as a one-off compose service before the bot and the worker start.
It is idempotent: running it again with the same settings changes nothing,
and running it with changed settings updates the existing streams.
"""
import asyncio
import logging
import os
from collections.abc import Awaitable

import nats
from nats.js import JetStreamContext
from nats.js.api import KeyValueConfig, ObjectStoreConfig, RetentionPolicy, StreamConfig
from nats.js.errors import BadRequestError

logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
logger = logging.getLogger('nats-migrate')

DAY = 24 * 60 * 60
# The 10058 error means "a stream with this name exists, but with a different config"
STREAM_NAME_IN_USE = 10058

# Tasks between the bot and the worker: watermark.tasks (bot -> worker), watermark.done (worker -> bot)
WATERMARK_STREAM = StreamConfig(
    name='WATERMARK',
    subjects=['watermark.>'],
    retention=RetentionPolicy.LIMITS,
    max_age=DAY,
)


async def ensure_stream(js: JetStreamContext, config: StreamConfig) -> None:
    try:
        await js.add_stream(config)
        logger.info('Stream %s is ready', config.name)
    except BadRequestError as error:
        if error.err_code != STREAM_NAME_IN_USE:
            raise
        await js.update_stream(config)
        logger.info('Stream %s updated', config.name)


async def ensure_bucket(create: Awaitable[object], name: str) -> None:
    # A bucket is a stream too; an existing one with other settings is kept as is,
    # because changing a bucket's settings is a decision for a person, not a script
    try:
        await create
        logger.info('Bucket %s is ready', name)
    except BadRequestError as error:
        if error.err_code != STREAM_NAME_IN_USE:
            raise
        logger.warning('Bucket %s already exists with other settings, keeping it', name)


async def main() -> None:
    nc = await nats.connect(os.environ['NATS_URL'])
    js = nc.jetstream()
    try:
        # aiogram FSM storage
        for bucket in (
            os.environ.get('FSM_STATES_BUCKET', 'fsm_states_aiogram'),
            os.environ.get('FSM_DATA_BUCKET', 'fsm_data_aiogram'),
        ):
            await ensure_bucket(js.create_key_value(KeyValueConfig(bucket=bucket)), bucket)
        # Photos: the bot puts the original, the worker puts the result; both expire after a day
        await ensure_bucket(
            js.create_object_store('watermark-images', ObjectStoreConfig(ttl=DAY)), 'watermark-images',
        )
        await ensure_stream(js, WATERMARK_STREAM)
        logger.info('NATS is ready')
    finally:
        await nc.close()


if __name__ == '__main__':
    asyncio.run(main())
