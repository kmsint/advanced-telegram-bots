from dynaconf import Dynaconf
from pydantic import BaseModel, ConfigDict

from bot.config import BotConfig
from database.config import DatabaseConfig
from logs.config import LoggingConfig


class NatsConfig(BaseModel):
    model_config = ConfigDict(extra='forbid')

    address: str


class Config(BaseModel):
    model_config = ConfigDict(extra='ignore')

    bot: BotConfig
    db: DatabaseConfig
    logging: LoggingConfig
    nats: NatsConfig


def parse_config() -> Config:
    settings = Dynaconf(
        envvar_prefix='APP_CONF',
        settings_files=['settings.toml', '.secrets.toml'],
        environments=True,
        env_switcher='APP_ENV',
        env='development',
        # Without merging, [default.bot] from .secrets.toml replaces [default.bot] from
        # settings.toml entirely and the bot loses everything except the token.
        merge_enabled=True,
    )
    # Dynaconf keys are case-insensitive but as_dict() returns them upper-cased
    return Config.model_validate(_lower_keys(settings.as_dict()))


def _lower_keys(value):
    if isinstance(value, dict):
        return {key.lower(): _lower_keys(item) for key, item in value.items()}
    return value
