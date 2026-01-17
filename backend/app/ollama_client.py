"""Memory-optimized Ollama client with streaming support."""
import aiohttp
import asyncio
import logging
from typing import Optional, AsyncIterator, List
import json

from app.config import settings
from app.models import Message
from app.utils import LRUCache, hash_text

logger = logging.getLogger(__name__)


class OllamaClient:
    """Singleton Ollama client with LRU caching and fallback support."""
    
    _instance: Optional['OllamaClient'] = None
    _initialized: bool = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self.base_url = settings.OLLAMA_BASE_URL
            self.default_model = settings.DEFAULT_MODEL
            self.fallback_model = settings.FALLBACK_MODEL
            self.timeout = settings.LLM_TIMEOUT
            self.cache = LRUCache(max_size=settings.LRU_CACHE_SIZE)
            self.available_models: List[str] = []
            self._initialized = True
            logger.info(f"OllamaClient initialized with base_url={self.base_url}")
    
    async def _check_connection(self) -> bool:
        """Check if Ollama is running."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/api/tags",
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        self.available_models = [m.get("name", "") for m in data.get("models", [])]
                        logger.info(f"Ollama connected. Available models: {self.available_models}")
                        return True
        except Exception as e:
            logger.warning(f"Ollama connection check failed: {e}")
            return False
    
    async def _ensure_model(self, model: str) -> str:
        """Ensure model is available, fallback if not."""
        if not self.available_models:
            await self._check_connection()
        
        if model not in self.available_models:
            logger.warning(f"Model {model} not available, using fallback {self.fallback_model}")
            return self.fallback_model
        return model
    
    def _get_cache_key(self, messages: List[Message], model: str) -> str:
        """Generate cache key for messages."""
        content = f"{model}:{json.dumps([m.dict() for m in messages], sort_keys=True)}"
        return hash_text(content)
    
    async def chat(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        stream: bool = False,
        temperature: float = 0.7,
        max_tokens: int = 512
    ) -> Optional[dict]:
        """Chat with Ollama (non-streaming)."""
        model = model or self.default_model
        model = await self._ensure_model(model)
        
        # Check cache
        cache_key = self._get_cache_key(messages, model)
        cached = self.cache.get(cache_key)
        if cached:
            logger.debug("Cache hit for chat request")
            return cached
        
        # Prepare request
        payload = {
            "model": model,
            "messages": [m.dict() for m in messages],
            "stream": stream,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=self.timeout)
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"Ollama API error: {response.status} - {error_text}")
                        return None
                    
                    data = await response.json()
                    
                    # Cache response
                    self.cache.put(cache_key, data)
                    
                    return data
        except asyncio.TimeoutError:
            logger.error(f"Ollama request timeout after {self.timeout}s")
            return None
        except Exception as e:
            logger.error(f"Ollama chat error: {e}")
            return None
    
    async def chat_stream(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 512
    ) -> AsyncIterator[dict]:
        """Stream chat responses from Ollama."""
        model = model or self.default_model
        model = await self._ensure_model(model)
        
        payload = {
            "model": model,
            "messages": [m.dict() for m in messages],
            "stream": True,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=self.timeout)
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"Ollama stream error: {response.status} - {error_text}")
                        yield {"error": error_text}
                        return
                    
                    async for line in response.content:
                        if line:
                            try:
                                decoded = line.decode('utf-8').strip()
                                if decoded:
                                    data = json.loads(decoded)
                                    yield data
                            except json.JSONDecodeError:
                                continue
        except Exception as e:
            logger.error(f"Ollama stream error: {e}")
            yield {"error": str(e)}


# Global singleton instance
ollama_client = OllamaClient()

