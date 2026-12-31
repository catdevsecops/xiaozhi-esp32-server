from abc import ABC, abstractmethod
from config.logger import setup_logging
from core.utils.i18n import resolve_language

TAG = __name__
logger = setup_logging()


class MemoryProviderBase(ABC):
    def __init__(self, config):
        self.config = config
        self.role_id = None
        # Global product language, resolved once from env/config. Every provider
        # inherits it via self.language; how each uses it varies (local prompt,
        # result-wrapper labels, best-effort hint to an external SDK).
        self.language = resolve_language(config)

    def set_llm(self, llm):
        self.llm = llm

    @abstractmethod
    async def save_memory(self, msgs, session_id=None):
        """Save a new memory for specific role and return memory ID"""
        print("this is base func", msgs)

    @abstractmethod
    async def query_memory(self, query: str) -> str:
        """Query memories for specific role based on similarity"""
        return "please implement query method"

    def init_memory(self, role_id, llm, language=None, **kwargs):
        self.role_id = role_id
        self.llm = llm
        # An explicit language wins; otherwise keep the globally resolved one
        # set in __init__.
        if language:
            self.language = language
