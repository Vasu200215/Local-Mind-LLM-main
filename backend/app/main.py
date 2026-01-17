"""FastAPI main application with all endpoints."""
import logging
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from typing import Optional
import json

from app.config import settings
from app.models import (
    ChatRequest, ChatResponse, EmbedRequest, EmbedResponse,
    RAGRequest, RAGResponse, HealthResponse, Message
)
from app.ollama_client import ollama_client
from app.embedding_client import embedding_client
from app.rag_pipeline import rag_pipeline
from app.utils import get_memory_usage_mb

# Configure logging
handlers = [logging.StreamHandler()]
if settings.LOG_FILE:
    handlers.append(logging.FileHandler(settings.LOG_FILE))

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=handlers
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="LocalMind API",
    description="API-key-free local AI platform optimized for low-RAM laptops",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("LocalMind API starting up...")
    # Check Ollama connection
    await ollama_client._check_connection()
    logger.info("Startup complete")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    try:
        await ollama_client._check_connection()
        models = ollama_client.available_models
        memory_usage = get_memory_usage_mb()
        return HealthResponse(
            status="healthy",
            models=models,
            memory_usage_mb=memory_usage
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(status="unhealthy", models=[])


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat endpoint with optional streaming."""
    if request.stream:
        # Return streaming response
        return StreamingResponse(
            _stream_chat(request),
            media_type="text/event-stream"
        )
    else:
        # Non-streaming response
        try:
            response = await ollama_client.chat(
                messages=request.messages,
                model=request.model,
                stream=False,
                temperature=request.temperature,
                max_tokens=request.max_tokens
            )
            
            if not response:
                raise HTTPException(status_code=500, detail="Ollama request failed")
            
            message = Message(
                role=response.get("message", {}).get("role", "assistant"),
                content=response.get("message", {}).get("content", "")
            )
            
            return ChatResponse(
                model=response.get("model", request.model or settings.DEFAULT_MODEL),
                message=message,
                usage=response.get("usage", {})
            )
        except Exception as e:
            logger.error(f"Chat error: {e}")
            raise HTTPException(status_code=500, detail=str(e))


async def _stream_chat(request: ChatRequest):
    """Stream chat responses."""
    try:
        async for chunk in ollama_client.chat_stream(
            messages=request.messages,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens
        ):
            if "error" in chunk:
                yield f"data: {json.dumps({'error': chunk['error']})}\n\n"
                break
            
            content = chunk.get("message", {}).get("content", "")
            if content:
                yield f"data: {json.dumps({'content': content, 'done': chunk.get('done', False)})}\n\n"
            
            if chunk.get("done", False):
                break
    except Exception as e:
        logger.error(f"Stream error: {e}")
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


@app.post("/embed", response_model=EmbedResponse)
async def embed(request: EmbedRequest):
    """Generate embeddings for texts."""
    try:
        if len(request.texts) > 100:
            raise HTTPException(status_code=400, detail="Maximum 100 texts allowed")
        
        embeddings = embedding_client.embed(request.texts)
        
        return EmbedResponse(
            embeddings=embeddings,
            model=request.model or settings.EMBEDDING_MODEL,
            usage={"total_tokens": len(request.texts)}
        )
    except Exception as e:
        logger.error(f"Embedding error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest")
async def ingest_file(file: UploadFile = File(...)):
    """Ingest a PDF or TXT file into the vector store."""
    try:
        # Check file type
        file_type = file.filename.split('.')[-1].lower() if file.filename else ""
        if file_type not in ['pdf', 'txt', 'text']:
            raise HTTPException(status_code=400, detail="Only PDF and TXT files are supported")
        
        # Read file content
        content = await file.read()
        
        # Ingest file
        result = rag_pipeline.ingest_file(
            filename=file.filename or "unknown",
            file_content=content,
            file_type=file_type
        )
        
        return {
            "status": "success",
            **result
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Ingestion error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/rag", response_model=RAGResponse)
async def rag(request: RAGRequest):
    """RAG endpoint: search documents and generate answer."""
    if request.stream:
        return StreamingResponse(
            _stream_rag(request),
            media_type="text/event-stream"
        )
    else:
        try:
            # Search for relevant chunks
            sources = rag_pipeline.search(request.query, top_k=request.top_k)
            
            if not sources:
                return RAGResponse(
                    answer="No relevant documents found.",
                    sources=[],
                    model=request.model or settings.DEFAULT_MODEL,
                    usage={}
                )
            
            # Build context from sources
            context = "\n\n".join([f"[{s['filename']}]\n{s['content']}" for s in sources])
            
            # Create prompt with context
            system_message = Message(
                role="system",
                content="You are a helpful assistant. Answer questions based on the provided context. If the context doesn't contain enough information, say so."
            )
            user_message = Message(
                role="user",
                content=f"Context:\n{context}\n\nQuestion: {request.query}\n\nAnswer:"
            )
            
            # Get answer from LLM
            response = await ollama_client.chat(
                messages=[system_message, user_message],
                model=request.model,
                stream=False,
                max_tokens=512
            )
            
            if not response:
                raise HTTPException(status_code=500, detail="LLM request failed")
            
            answer = response.get("message", {}).get("content", "")
            
            return RAGResponse(
                answer=answer,
                sources=sources,
                model=response.get("model", request.model or settings.DEFAULT_MODEL),
                usage=response.get("usage", {})
            )
        except Exception as e:
            logger.error(f"RAG error: {e}")
            raise HTTPException(status_code=500, detail=str(e))


async def _stream_rag(request: RAGRequest):
    """Stream RAG responses."""
    try:
        # Search for relevant chunks
        sources = rag_pipeline.search(request.query, top_k=request.top_k)
        
        if not sources:
            yield f"data: {json.dumps({'content': 'No relevant documents found.', 'done': True})}\n\n"
            return
        
        # Build context
        context = "\n\n".join([f"[{s['filename']}]\n{s['content']}" for s in sources])
        
        # Create prompt
        system_message = Message(
            role="system",
            content="You are a helpful assistant. Answer questions based on the provided context."
        )
        user_message = Message(
            role="user",
            content=f"Context:\n{context}\n\nQuestion: {request.query}\n\nAnswer:"
        )
        
        # Stream answer
        full_answer = ""
        async for chunk in ollama_client.chat_stream(
            messages=[system_message, user_message],
            model=request.model,
            max_tokens=512
        ):
            if "error" in chunk:
                yield f"data: {json.dumps({'error': chunk['error']})}\n\n"
                break
            
            content = chunk.get("message", {}).get("content", "")
            if content:
                full_answer += content
                yield f"data: {json.dumps({'content': content, 'done': chunk.get('done', False)})}\n\n"
            
            if chunk.get("done", False):
                # Send sources at the end
                yield f"data: {json.dumps({'sources': sources, 'done': True})}\n\n"
                break
    except Exception as e:
        logger.error(f"RAG stream error: {e}")
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        log_level=settings.LOG_LEVEL.lower(),
        workers=1  # Single worker for memory efficiency
    )

