"""RAG pipeline with PDF/TXT ingestion and ChromaDB vector store."""
import logging
import os
from typing import List, Dict, Any, Optional
from pathlib import Path
import PyPDF2
import io

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.embedding_client import embedding_client
from app.utils import chunk_text, get_memory_usage_mb

logger = logging.getLogger(__name__)


class RAGPipeline:
    """RAG pipeline with document ingestion and retrieval."""
    
    _instance: Optional['RAGPipeline'] = None
    _initialized: bool = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self.chroma_client = None
            self.collection = None
            self._initialized = True
            logger.info("RAGPipeline initialized")
    
    def _init_chroma(self):
        """Initialize ChromaDB client and collection (lazy loading)."""
        if self.chroma_client is None:
            try:
                # Use disk-backed persistent storage
                self.chroma_client = chromadb.PersistentClient(
                    path=settings.CHROMA_DB_PATH,
                    settings=ChromaSettings(
                        anonymized_telemetry=False,
                        allow_reset=True
                    )
                )
                
                # Get or create collection
                self.collection = self.chroma_client.get_or_create_collection(
                    name="localmind_documents",
                    metadata={"hnsw:space": "cosine"}
                )
                logger.info(f"ChromaDB initialized at {settings.CHROMA_DB_PATH}")
            except Exception as e:
                logger.error(f"Failed to initialize ChromaDB: {e}")
                raise
    
    def _extract_text_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF file."""
        try:
            pdf_file = io.BytesIO(file_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            logger.error(f"Error extracting PDF text: {e}")
            raise
    
    def _extract_text_from_txt(self, file_content: bytes) -> str:
        """Extract text from TXT file."""
        try:
            return file_content.decode('utf-8')
        except UnicodeDecodeError:
            # Try with error handling
            return file_content.decode('utf-8', errors='ignore')
    
    def ingest_file(self, filename: str, file_content: bytes, file_type: str) -> Dict[str, Any]:
        """Ingest a file (PDF or TXT) into the vector store."""
        # Check file size
        file_size_mb = len(file_content) / (1024 * 1024)
        if file_size_mb > settings.MAX_FILE_SIZE_MB:
            raise ValueError(f"File size ({file_size_mb:.2f}MB) exceeds limit ({settings.MAX_FILE_SIZE_MB}MB)")
        
        # Initialize ChromaDB if needed
        self._init_chroma()
        
        # Extract text
        if file_type.lower() == 'pdf':
            text = self._extract_text_from_pdf(file_content)
        elif file_type.lower() in ['txt', 'text']:
            text = self._extract_text_from_txt(file_content)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
        
        if not text.strip():
            raise ValueError("No text extracted from file")
        
        # Save file to documents directory
        file_path = os.path.join(settings.DOCUMENTS_PATH, filename)
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        # Chunk text
        chunks = chunk_text(text, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        logger.info(f"Split document into {len(chunks)} chunks")
        
        # Generate embeddings in batches
        embeddings = embedding_client.embed(chunks)
        
        # Prepare data for ChromaDB
        ids = [f"{filename}_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "filename": filename,
                "chunk_index": i,
                "chunk_size": len(chunk.split())
            }
            for i, chunk in enumerate(chunks)
        ]
        
        # Add to ChromaDB
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )
        
        logger.info(f"Ingested {filename}: {len(chunks)} chunks, {len(embeddings)} embeddings")
        
        return {
            "filename": filename,
            "chunks": len(chunks),
            "file_size_mb": file_size_mb
        }
    
    def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Search for relevant chunks using RAG."""
        if not query.strip():
            return []
        
        # Initialize ChromaDB if needed
        self._init_chroma()
        
        # Generate query embedding
        query_embedding = embedding_client.embed_single(query)
        
        # Search in ChromaDB
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )
        
        # Format results
        sources = []
        if results['documents'] and len(results['documents']) > 0:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i] if results['metadatas'] else {}
                distance = results['distances'][0][i] if results['distances'] else 0.0
                sources.append({
                    "content": doc,
                    "filename": metadata.get("filename", "unknown"),
                    "chunk_index": metadata.get("chunk_index", 0),
                    "score": 1.0 - distance  # Convert distance to similarity
                })
        
        return sources
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store."""
        self._init_chroma()
        count = self.collection.count()
        return {
            "total_chunks": count,
            "memory_usage_mb": get_memory_usage_mb()
        }


# Global singleton instance
rag_pipeline = RAGPipeline()


