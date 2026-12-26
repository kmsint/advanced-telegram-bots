import asyncio
import logging
import os

from faststream import AckPolicy, FastStream, Logger
from faststream.nats import JStream, NatsBroker, PullSub
from nats.js.api import ConsumerConfig
from nats.js.errors import ObjectNotFoundError

from contracts import DONE_SUBJECT, IMAGES_BUCKET, STREAM, TASKS_SUBJECT, WatermarkDone, WatermarkTask
from watermark import put_watermark

logging.basicConfig(level=logging.INFO)

# -1: keep reconnecting until NATS is back (the default gives up after 60 attempts)
broker = NatsBroker(os.environ['NATS_URL'], max_reconnect_attempts=-1)
app = FastStream(broker)

# The stream is created by nats-migrate; the worker only uses it
stream = JStream(name=STREAM, declare=False)


@broker.subscriber(
    TASKS_SUBJECT,
    stream=stream,
    durable='img-converter',  # one durable consumer: several worker replicas share the tasks
    pull_sub=PullSub(batch_size=10),
    # An unexpected error (NATS hiccup, worker restart) makes NATS redeliver the task, at most 5 times
    ack_policy=AckPolicy.NACK_ON_ERROR,
    config=ConsumerConfig(max_deliver=5, ack_wait=60),
)
async def handle_task(task: WatermarkTask, logger: Logger) -> None:
    images = await broker.object_storage(IMAGES_BUCKET, declare=False)
    result_key = f'out-{task.task_id}'
    try:
        original = (await images.get(task.image_key)).data
        # Pillow is synchronous: run it in a thread so the worker keeps talking to NATS
        result = await asyncio.to_thread(put_watermark, original, task.watermark)
    except (ObjectNotFoundError, OSError, ValueError) as error:
        # A missing or broken photo will not get better on retry: report the failure and ack
        logger.warning('Task %s failed: %s', task.task_id, error)
        done = WatermarkDone(task_id=task.task_id, chat_id=task.chat_id, ok=False, error=str(error))
    else:
        await images.put(result_key, result)
        done = WatermarkDone(task_id=task.task_id, chat_id=task.chat_id, ok=True, result_key=result_key)
        logger.info('Task %s done', task.task_id)
    await broker.publish(done, DONE_SUBJECT, stream=STREAM)


if __name__ == '__main__':
    asyncio.run(app.run())
