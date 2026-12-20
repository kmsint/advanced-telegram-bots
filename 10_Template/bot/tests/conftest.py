import asyncio
import os

import pytest
from faststream.nats import NatsBroker

from config import Config, parse_config

# The integration tests need the same NATS and PostgreSQL the bot uses, with nats-migrate
# and `alembic upgrade head` already done; the settings come from APP_CONF_* variables.
needs_services = pytest.mark.skipif(
    'APP_CONF_DB__HOST' not in os.environ, reason='needs NATS and PostgreSQL (set APP_CONF_* variables)',
)


@pytest.fixture
def config() -> Config:
    return parse_config()


@pytest.fixture
async def broker(config):
    broker = NatsBroker(config.nats.address)
    # nats-py keeps retrying the first connection; a test should fail instead of hanging
    await asyncio.wait_for(broker.connect(), timeout=10)
    yield broker
    await broker.stop()
