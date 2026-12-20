from pathlib import Path

from fluent_compiler.bundle import FluentBundle
from fluentogram import FluentTranslator, TranslatorHub

LOCALES_DIR = Path(__file__).parent / 'locales'
# The first locale of each chain is the user's; the next ones are fallbacks for missing keys
LOCALE_CHAINS = {
    'ru': ('ru', 'en'),
    'en': ('en',),
}


def i18n_factory() -> TranslatorHub:
    return TranslatorHub(
        LOCALE_CHAINS,
        [
            FluentTranslator(
                locale=locale,
                translator=FluentBundle.from_files(
                    locale=locale,
                    filenames=[str(LOCALES_DIR / locale / 'LC_MESSAGES' / 'txt.ftl')],
                ),
            )
            for locale in LOCALE_CHAINS
        ],
        root_locale='en',
    )
