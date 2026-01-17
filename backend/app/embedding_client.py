"""Memory-optimized embedding client using BGE-small."""
import logging
from typing import List, Optional
import numpy as np

from app.config import settings
from app.utils import LRUCache, hash_text

logger = logging.getLogger(__name__)


class EmbeddingClient:
    """Singleton embedding client with batch processing and caching."""
    
    _instance: Optional['EmbeddingClient'] = None
    _initialized: bool = False
    _model = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self.model_name = settings.EMBEDDING_MODEL
            self.embedding_dim = settings.EMBEDDING_DIM
            self.batch_size = settings.EMBEDDING_BATCH_SIZE
            self.cache = LRUCache(max_size=settings.LRU_CACHE_SIZE)
            self._model = None
            self._initialized = True
            logger.info(f"EmbeddingClient initialized with model={self.model_name}")
    
    def _load_model(self):
        """Lazy load the embedding model."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                logger.info(f"Loading embedding model: {self.model_name}")
                self._model = SentenceTransformer(self.model_name)
                logger.info("Embedding model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load embedding model: {e}")
                raise
    
    def _get_cache_key(self, texts: List[str]) -> str:
        """Generate cache key for texts."""
        content = ":".join(sorted(texts))
        return hash_text(content)
    
    def embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for texts with batch processing and caching."""
        if not texts:
            return []
        
        # Check cache
        cache_key = self._get_cache_key(texts)
        cached = self.cache.get(cache_key)
        if cached:
            logger.debug(f"Cache hit for {len(texts)} texts")
            return cached
        
        # Load model if needed
        self._load_model()
        
        if self._model is None:
            logger.error("Embedding model not available, returning dummy embeddings")
            # Return dummy embeddings as fallback
            return [[0.0] * self.embedding_dim for _ in texts]
        
        # Process in batches to save memory
        all_embeddings = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            try:
                embeddings = self._model.encode(
                    batch,
                    normalize_embeddings=True,
                    show_progress_bar=False,
                    batch_size=len(batch)
                )
                # Convert numpy array to list
                embeddings_list = embeddings.tolist() if isinstance(embeddings, np.ndarray) else embeddings
                all_embeddings.extend(embeddings_list)
            except Exception as e:
                logger.error(f"Error encoding batch: {e}")
                # Fallback: dummy embeddings for failed batch
                all_embeddings.extend([[0.0] * self.embedding_dim for _ in batch])
        
        # Cache result
        self.cache.put(cache_key, all_embeddings)
        
        return all_embeddings
    
    def embed_single(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        return self.embed([text])[0]


# Global singleton instance
embedding_client = EmbeddingClient()


