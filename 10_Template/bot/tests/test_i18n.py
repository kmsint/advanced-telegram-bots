import re
from pathlib import Path

from fluent.syntax import FluentParser, ast

from I18N.factory import LOCALE_CHAINS, LOCALES_DIR

PROJECT = Path(__file__).parents[2]


def keys(locale: str) -> set[str]:
    text = (LOCALES_DIR / locale / 'LC_MESSAGES' / 'txt.ftl').read_text()
    return {entry.id.name for entry in FluentParser().parse(text).body if isinstance(entry, ast.Message)}


def test_every_locale_has_the_same_keys():
    assert keys('ru') == keys('en')


def used_keys() -> set[str]:
    found = set()
    for path in [*PROJECT.glob('bot/**/*.py')]:
        if 'tests' in path.parts:
            continue
        code = path.read_text()
        found |= set(re.findall(r"I18nFormat\('([\w-]+)'", code))
        # i18n.user.info(...) -> user-info
        found |= {match.replace('.', '-') for match in re.findall(r'i18n\.((?:\w+\.)*\w+)\(', code)}
    return found - {'get'}  # i18n.get(key) in the I18nFormat widget


def test_every_key_used_in_code_exists():
    assert used_keys(), 'the regexes found nothing, so the test checks nothing'
    for locale in LOCALE_CHAINS:
        assert used_keys() <= keys(locale), locale
