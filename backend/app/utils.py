"""Utility functions for memory optimization and caching."""
from collections import OrderedDict
from typing import Any, Optional
import hashlib
import logging
import psutil
import os


logger = logging.getLogger(__name__)


class LRUCache:
    """Memory-efficient LRU cache with size limit."""
    
    def __init__(self, max_size: int = 100):
        self.max_size = max_size
        self.cache: OrderedDict[str, Any] = OrderedDict()
    
    def get(self, key: str) -> Optional[Any]:
        """Get item from cache, moving it to end (most recently used)."""
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        return None
    
    def put(self, key: str, value: Any) -> None:
        """Add item to cache, evicting oldest if at capacity."""
        if key in self.cache:
            self.cache.move_to_end(key)
        else:
            if len(self.cache) >= self.max_size:
                # Remove oldest item (first in OrderedDict)
                self.cache.popitem(last=False)
        self.cache[key] = value
    
    def clear(self) -> None:
        """Clear all cache entries."""
        self.cache.clear()
    
    def size(self) -> int:
        """Get current cache size."""
        return len(self.cache)


def hash_text(text: str) -> str:
    """Generate hash for text (used as cache key)."""
    return hashlib.md5(text.encode()).hexdigest()


def get_memory_usage_mb() -> float:
    """Get current process memory usage in MB."""
    try:
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    except Exception as e:
        logger.warning(f"Failed to get memory usage: {e}")
        return 0.0


def check_memory_threshold(threshold_mb: float = 3500.0) -> bool:
    """Check if memory usage exceeds threshold."""
    usage = get_memory_usage_mb()
    if usage > threshold_mb:
        logger.warning(f"Memory usage ({usage:.1f}MB) exceeds threshold ({threshold_mb}MB)")
        return True
    return False


def chunk_text(text: str, chunk_size: int, overlap: int = 50) -> list[str]:
    """Split text into chunks with overlap."""
    if not text:
        return []
    
    words = text.split()
    chunks = []
    current_chunk = []
    current_size = 0
    
    for word in words:
        word_size = len(word.split())
        if current_size + word_size > chunk_size and current_chunk:
            chunks.append(" ".join(current_chunk))
            # Keep overlap words for next chunk
            overlap_words = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
            current_chunk = overlap_words
            current_size = len(overlap_words)
        
        current_chunk.append(word)
        current_size += word_size
    
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    
    return chunks


