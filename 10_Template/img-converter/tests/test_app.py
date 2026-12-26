"""Runs the worker against a real NATS server (set NATS_URL), the way it runs in compose."""
import asyncio
import io
import os
import uuid

import nats
import pytest
from nats.js.api import DeliverPolicy, ObjectStoreConfig, StreamConfig
from PIL import Image

from contracts import DONE_SUBJECT, IMAGES_BUCKET, STREAM, TASKS_SUBJECT, WatermarkDone, WatermarkTask

pytestmark = pytest.mark.skipif('NATS_URL' not in os.environ, reason='needs a NATS server with JetStream')


@pytest.fixture
async def js():
    # nats-py keeps retrying the first connection; a test should fail instead of hanging
    nc = await asyncio.wait_for(nats.connect(os.environ['NATS_URL']), timeout=10)
    js = nc.jetstream()
    # The same settings as nats/migration.py, so the call is a no-op where nats-migrate already ran
    await js.add_stream(StreamConfig(name=STREAM, subjects=['watermark.>'], max_age=24 * 60 * 60))
    await js.create_object_store(IMAGES_BUCKET, ObjectStoreConfig(ttl=24 * 60 * 60))
    yield js
    await nc.close()


async def run_task(js, image: bytes) -> WatermarkDone:
    images = await js.object_store(IMAGES_BUCKET)
    task = WatermarkTask(task_id=uuid.uuid4(), chat_id=42, watermark='Test', image_key=f'in-{uuid.uuid4()}')
    await images.put(task.image_key, image)
    done = await js.subscribe(DONE_SUBJECT, deliver_policy=DeliverPolicy.NEW)
    await js.publish(TASKS_SUBJECT, task.model_dump_json().encode(), stream=STREAM)
    while True:
        message = await done.next_msg(timeout=20)
        await message.ack()
        result = WatermarkDone.model_validate_json(message.data)
        if result.task_id == task.task_id:
            await done.unsubscribe()
            return result


# One test, because a FastStream broker is started once per process
async def test_worker(js):
    from app import broker

    await broker.start()
    try:
        # With the default limit the worker stays up but never sees NATS again after a two-minute outage
        assert broker.connection.options['max_reconnect_attempts'] == -1
        buffer = io.BytesIO()
        Image.new('RGB', (640, 480), 'white').save(buffer, format='PNG')
        result = await run_task(js, buffer.getvalue())
        assert result.ok and result.chat_id == 42
        photo = (await (await js.object_store(IMAGES_BUCKET)).get(result.result_key)).data
        assert Image.open(io.BytesIO(photo)).format == 'JPEG'

        result = await run_task(js, b'not a photo')
        assert not result.ok and result.error
    finally:
        await broker.stop()
