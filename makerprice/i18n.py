"""Offline UI catalogs. Document keys and user-entered values are never localized."""
import json
from pathlib import Path

LANGUAGES = {'pt': 'Português', 'en': 'English', 'es': 'Español', 'de': 'Deutsch',
             'fr': 'Français', 'zh': '简体中文', 'ja': '日本語'}
_catalog = {}


def resolve_language(preference, system_tag):
    if preference in LANGUAGES:
        return preference
    language = system_tag.replace('_', '-').split('-')[0].lower()
    return language if language in LANGUAGES else 'en'


def use_language(code):
    global _catalog
    _catalog = {} if code == 'pt' else json.loads(
        (Path(__file__).parent / 'locales' / f'{code}.json').read_text(encoding='utf-8'))


def tr(source):
    return _catalog.get(source, source)
