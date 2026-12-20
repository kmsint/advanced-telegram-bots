from pydantic import BaseModel, ConfigDict, SecretStr
from sqlalchemy import URL


class DatabaseConfig(BaseModel):
    model_config = ConfigDict(extra='forbid')

    host: str  # host:port, e.g. "postgres:5432"
    db_name: str
    adapter: str = 'asyncpg'
    username: SecretStr
    password: SecretStr
    echo: bool = False

    @property
    def url(self) -> URL:
        # URL.create escapes special characters in the password itself
        host, _, port = self.host.partition(':')
        return URL.create(
            drivername=f'postgresql+{self.adapter}',
            username=self.username.get_secret_value(),
            password=self.password.get_secret_value(),
            host=host,
            port=int(port) if port else None,
            database=self.db_name,
        )
