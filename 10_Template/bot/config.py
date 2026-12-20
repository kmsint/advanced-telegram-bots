from pydantic import BaseModel, ConfigDict, SecretStr


class FSMConfig(BaseModel):
    model_config = ConfigDict(extra='forbid')

    states_bucket: str
    data_bucket: str


class BotConfig(BaseModel):
    model_config = ConfigDict(extra='forbid')

    token: SecretStr
    api_server: str = ''
    fsm: FSMConfig
