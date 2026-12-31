"""
Internationalization (i18n) helper.

Single, global resolver for the product's human language. The language is
GLOBAL (not per-agent): it is resolved once from the environment or the server
config and reused everywhere (memory summaries, etc.).

Resolution precedence:
    1. SERVER_LANGUAGE environment variable (set via the chart's global.language)
    2. config["server"]["language"]
    3. DEFAULT_LANGUAGE (zh) — the upstream original, used when nothing is set
       or the requested language is unknown.
"""

import os

# Default/fallback language — the upstream original. Chosen when nothing is
# configured or an unknown language is requested.
DEFAULT_LANGUAGE = "zh"

# Languages the product knows how to generate content in. Consumers (e.g. the
# memory prompts) may support a subset; they should fall back to DEFAULT_LANGUAGE
# for anything they do not have a translation for.
SUPPORTED_LANGUAGES = ("zh", "en", "pt_BR")


def resolve_language(config=None, supported=SUPPORTED_LANGUAGES):
    """Resolve the global product language.

    Args:
        config: the loaded server config dict (optional). config["server"]["language"]
            is consulted when SERVER_LANGUAGE is not set.
        supported: iterable of languages the caller can actually produce. A
            resolved value outside this set falls back to DEFAULT_LANGUAGE.

    Returns:
        A language code guaranteed to be in `supported` (so callers never need
        their own fallback).
    """
    lang = os.getenv("SERVER_LANGUAGE")
    if not lang and config:
        lang = (config.get("server") or {}).get("language")
    if not lang or lang not in supported:
        return DEFAULT_LANGUAGE
    return lang
