"""Pydantic models for API requests and responses."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal


class Message(BaseModel):
    """Chat message model."""
    role: Literal["system", "user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    """Request model for /chat endpoint."""
    messages: List[Message]
    model: Optional[str] = Field(default="phi3:mini", description="Ollama model name")
    stream: Optional[bool] = Field(default=False, description="Enable streaming")
    temperature: Optional[float] = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(default=512, ge=1, le=2048)


class ChatResponse(BaseModel):
    """Response model for /chat endpoint (non-streaming)."""
    model: str
    message: Message
    usage: Dict[str, int] = Field(default_factory=lambda: {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})


class EmbedRequest(BaseModel):
    """Request model for /embed endpoint."""
    texts: List[str] = Field(..., min_items=1, max_items=100)
    model: Optional[str] = Field(default="BAAI/bge-small-en-v1.5")


class EmbedResponse(BaseModel):
    """Response model for /embed endpoint."""
    embeddings: List[List[float]]
    model: str
    usage: Dict[str, int] = Field(default_factory=lambda: {"total_tokens": 0})


class RAGRequest(BaseModel):
    """Request model for /rag endpoint."""
    query: str
    model: Optional[str] = Field(default="phi3:mini")
    top_k: Optional[int] = Field(default=3, ge=1, le=10)
    stream: Optional[bool] = Field(default=False)


class RAGResponse(BaseModel):
    """Response model for /rag endpoint (non-streaming)."""
    answer: str
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    model: str
    usage: Dict[str, int] = Field(default_factory=lambda: {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})


class HealthResponse(BaseModel):
    """Response model for /health endpoint."""
    status: str
    models: List[str] = Field(default_factory=list)
    memory_usage_mb: Optional[float] = None


