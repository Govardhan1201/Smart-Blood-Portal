"""
Internationalisation (i18n) service.
Loads translation strings from JSON files in app/translations/.
Language is stored in Flask session. Falls back to English if key is missing.
"""
import json
import os
from flask import session, current_app

SUPPORTED_LANGUAGES = {
    'en': 'English',
    'te': 'తెలుగు',
    'hi': 'हिन्दी',
}

_cache: dict = {}


def _load_translations(lang: str) -> dict:
    """Load and cache translation file for the given language code."""
    if lang not in _cache:
        translations_dir = os.path.join(current_app.root_path, 'translations')
        filepath = os.path.join(translations_dir, f'{lang}.json')
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                _cache[lang] = json.load(f)
        else:
            _cache[lang] = {}
    return _cache[lang]


def get_translation(key: str) -> str:
    """
    Returns the translated string for the current session language.
    Falls back to English, then to the key itself.
    Usage in Jinja2:  {{ t('nav.home') }}
    """
    lang = session.get('lang', 'en')
    strings = _load_translations(lang)
    if key in strings:
        return strings[key]
    if lang != 'en':
        en_strings = _load_translations('en')
        if key in en_strings:
            return en_strings[key]
    return key


def set_language(lang: str):
    """Sets the active language in the session."""
    if lang in SUPPORTED_LANGUAGES:
        session['lang'] = lang
