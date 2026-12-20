import os
import shutil
from pathlib import Path

from config import parse_config

TEMPLATE_ROOT = Path(__file__).resolve().parents[2]


def test_secrets_merge_into_settings(tmp_path, monkeypatch):
    shutil.copy(TEMPLATE_ROOT / 'settings.toml', tmp_path / 'settings.toml')
    (tmp_path / '.secrets.toml').write_text(
        '[default.bot]\ntoken = "42:SECRET"\n\n[default.db]\nusername = "u"\npassword = "p"\n'
    )
    for name in list(os.environ):
        if name.startswith('APP_CONF_') or name == 'APP_ENV':
            monkeypatch.delenv(name)
    # Dynaconf looks for the files next to config.py first, where a developer's real
    # .secrets.toml may lie; point it at the temporary directory instead.
    monkeypatch.setenv('ROOT_PATH_FOR_DYNACONF', str(tmp_path))

    config = parse_config()

    # From .secrets.toml
    assert config.bot.token.get_secret_value() == '42:SECRET'
    assert config.db.username.get_secret_value() == 'u'
    # From settings.toml, in the same sections
    assert config.bot.fsm is not None
    assert config.db.host == 'postgres:5432'
    assert config.db.db_name == 'bot'
    assert config.nats.address == 'nats://nats:4222'


def test_environment_variables_override_files(tmp_path, monkeypatch):
    shutil.copy(TEMPLATE_ROOT / 'settings.toml', tmp_path / 'settings.toml')
    (tmp_path / '.secrets.toml').write_text('[default.bot]\ntoken = "42:SECRET"\n')
    monkeypatch.setenv('ROOT_PATH_FOR_DYNACONF', str(tmp_path))
    monkeypatch.setenv('APP_CONF_DB__HOST', 'localhost:5433')
    monkeypatch.setenv('APP_CONF_DB__USERNAME', 'u')
    monkeypatch.setenv('APP_CONF_DB__PASSWORD', 'p')

    assert parse_config().db.host == 'localhost:5433'
