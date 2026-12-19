from pydantic import SecretStr, RedisDsn
from pydantic_settings import BaseSettings


class BotSettings(BaseSettings):
    bot_token: SecretStr
    # Без Redis бот хранит данные FSM в памяти, и они пропадают при перезапуске
    redis_dsn: RedisDsn | None = None
