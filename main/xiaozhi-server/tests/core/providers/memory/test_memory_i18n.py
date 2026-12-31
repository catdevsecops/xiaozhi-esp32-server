"""i18n tests across ALL memory providers.

Covers the shared language resolver, the mem_local_short prompt/label set
(including canonical JSON keys), the powermem result-wrapper labels, and that
the no-op providers accept a ``language`` kwarg. Also a parametrized guard that
no non-``zh`` localized string carries CJK characters.

External SDKs are not exercised here: mem0ai imports ``mem0`` at module load,
so we stub it; powermem imports its SDK lazily inside methods, so importing the
module is safe and we only touch its label dict / the base plumbing.
"""
from __future__ import annotations

import os
import re
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

# CJK unified ideographs range — used by the no-Chinese guard.
CJK_RE = re.compile(r"[一-鿿]")


@pytest.fixture(autouse=True)
def _clear_env():
    """Each test controls SERVER_LANGUAGE explicitly."""
    saved = os.environ.pop("SERVER_LANGUAGE", None)
    yield
    if saved is not None:
        os.environ["SERVER_LANGUAGE"] = saved
    else:
        os.environ.pop("SERVER_LANGUAGE", None)


# --------------------------------------------------------------------------
# Shared resolver (core/utils/i18n.py)
# --------------------------------------------------------------------------
def test_resolve_language_default_is_zh():
    from core.utils.i18n import resolve_language

    assert resolve_language(None) == "zh"
    assert resolve_language({}) == "zh"
    assert resolve_language({"server": {}}) == "zh"
    assert resolve_language({"server": {"language": ""}}) == "zh"


def test_resolve_language_from_config():
    from core.utils.i18n import resolve_language

    assert resolve_language({"server": {"language": "pt_BR"}}) == "pt_BR"
    assert resolve_language({"server": {"language": "en"}}) == "en"


def test_resolve_language_unknown_falls_back():
    from core.utils.i18n import resolve_language

    assert resolve_language({"server": {"language": "fr"}}) == "zh"


def test_resolve_language_env_precedence():
    from core.utils.i18n import resolve_language

    os.environ["SERVER_LANGUAGE"] = "en"
    assert resolve_language({"server": {"language": "pt_BR"}}) == "en"
    os.environ["SERVER_LANGUAGE"] = "fr"  # invalid env -> fallback
    assert resolve_language({"server": {"language": "en"}}) == "zh"


def test_resolve_language_supported_restriction():
    from core.utils.i18n import resolve_language

    # A language valid globally but outside the caller's supported set falls back.
    assert resolve_language({"server": {"language": "en"}}, supported=("zh",)) == "zh"


# --------------------------------------------------------------------------
# Base anchor
# --------------------------------------------------------------------------
def test_base_resolves_language_in_init_and_init_memory_override():
    from core.providers.memory.base import MemoryProviderBase

    class _Dummy(MemoryProviderBase):
        async def save_memory(self, msgs, session_id=None):
            return None

        async def query_memory(self, query):
            return ""

    # __init__ resolves from the given config block (a Memory block has no
    # "server" key, so it lands on the zh fallback)...
    d = _Dummy({"type": "nomem"})
    assert d.language == "zh"
    # ...and init_memory(language=...) overrides it with the resolved global.
    d.init_memory(role_id="dev1", llm=None, language="pt_BR")
    assert d.language == "pt_BR"
    # no explicit language keeps the previous value
    d.init_memory(role_id="dev1", llm=None)
    assert d.language == "pt_BR"


# --------------------------------------------------------------------------
# mem_local_short
# --------------------------------------------------------------------------
def _mem_local():
    import core.providers.memory.mem_local_short.mem_local_short as m

    return m


def test_mem_local_prompts_have_all_languages():
    m = _mem_local()
    assert set(m.SHORT_TERM_MEMORY_PROMPTS) == {"zh", "en", "pt_BR"}
    assert set(m.MEMORY_PAYLOAD_LABELS) == {"zh", "en", "pt_BR"}


def test_mem_local_canonical_keys_in_every_language():
    m = _mem_local()
    canonical = [
        "spatiotemporal_archive", "identity_map", "current_name",
        "characteristic_markers", "memory_cube", "event", "timestamp",
        "emotional_value", "related_items", "relevance_period_days",
        "relationship_network", "frequent_topics", "implicit_connections",
        "pending", "urgent_items", "potential_care", "memorable_quotes",
    ]
    old_keys = [
        "时空档案", "身份图谱", "记忆立方", "关系网络", "高频话题", "待响应", "高光语录",
        "arquivo_espaco_temporal", "mapa_identidade", "cubo_memorias",
        "rede_de_relacoes", "pendencias", "frases_marcantes",
    ]
    for lang, prompt in m.SHORT_TERM_MEMORY_PROMPTS.items():
        for key in canonical:
            assert f'"{key}"' in prompt, f"{lang} missing canonical key {key}"
        for key in old_keys:
            assert f'"{key}"' not in prompt, f"{lang} still has legacy key {key}"


def test_mem_local_zh_preserves_upstream_persona_and_quotes():
    m = _mem_local()
    zh = m.SHORT_TERM_MEMORY_PROMPTS["zh"]
    assert "时空记忆编织者" in zh  # original persona
    assert "user的原话" in zh  # instruction to keep the user's original words


def test_mem_local_language_instruction_appended():
    m = _mem_local()
    assert "português do Brasil" in m.get_memory_prompt("pt_BR")
    assert "must be written in" in m.get_memory_prompt("en")
    # zh gets no extra instruction (native output)
    assert m.get_memory_prompt("zh") == m.SHORT_TERM_MEMORY_PROMPTS["zh"]


def test_mem_local_resolve_memory_language_uses_shared_resolver():
    m = _mem_local()
    assert m.resolve_memory_language({"server": {"language": "en"}}) == "en"
    assert m.resolve_memory_language({"server": {"language": "fr"}}) == "zh"


# --------------------------------------------------------------------------
# powermem result-wrapper labels
# --------------------------------------------------------------------------
def test_powermem_labels_localized():
    import core.providers.memory.powermem.powermem as p

    assert set(p.POWERMEM_RESULT_LABELS) == {"zh", "en", "pt_BR"}
    assert p.POWERMEM_RESULT_LABELS["pt_BR"]["profile"] == "[Perfil do Usuário]"
    assert p.POWERMEM_RESULT_LABELS["en"]["memories"] == "[Related Memories]"


# --------------------------------------------------------------------------
# No-op providers accept the language kwarg without breaking
# --------------------------------------------------------------------------
@pytest.mark.parametrize("modpath,clsmod", [
    ("core.providers.memory.nomem.nomem", "nomem"),
    ("core.providers.memory.mem_report_only.mem_report_only", "mem_report_only"),
])
def test_noop_providers_accept_language(modpath, clsmod):
    import importlib

    mod = importlib.import_module(modpath)
    provider = mod.MemoryProvider({"type": clsmod}, None)
    # init_memory must accept language= via **kwargs and store it on the base.
    provider.init_memory(role_id="dev", llm=None, language="pt_BR")
    assert provider.language == "pt_BR"


def test_mem0ai_accepts_language_with_stubbed_sdk():
    """mem0ai imports mem0 at module load; stub it, then verify the provider
    stores the resolved language."""
    if "mem0" not in sys.modules:
        stub = types.ModuleType("mem0")
        stub.MemoryClient = lambda *a, **k: object()
        sys.modules["mem0"] = stub
    import importlib

    mod = importlib.import_module("core.providers.memory.mem0ai.mem0ai")
    provider = mod.MemoryProvider({"type": "mem0ai", "api_key": "x"})
    provider.init_memory(role_id="dev", llm=None, language="en")
    assert provider.language == "en"


# --------------------------------------------------------------------------
# Global anti-CJK guard: no non-zh localized string carries Chinese.
# --------------------------------------------------------------------------
def test_no_cjk_in_non_zh_localized_strings():
    m = _mem_local()
    import core.providers.memory.powermem.powermem as p

    offenders = []

    # mem_local prompts + language instruction (pt_BR/en must be CJK-free)
    for lang in ("pt_BR", "en"):
        if CJK_RE.search(m.get_memory_prompt(lang)):
            offenders.append(f"mem_local prompt[{lang}]")
    # mem_local payload labels
    for lang in ("pt_BR", "en"):
        for k, v in m.MEMORY_PAYLOAD_LABELS[lang].items():
            if CJK_RE.search(v):
                offenders.append(f"mem_local label[{lang}].{k}")
    # powermem wrapper labels
    for lang in ("pt_BR", "en"):
        for k, v in p.POWERMEM_RESULT_LABELS[lang].items():
            if CJK_RE.search(v):
                offenders.append(f"powermem label[{lang}].{k}")

    assert not offenders, f"CJK leaked into non-zh strings: {offenders}"
