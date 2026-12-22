from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.guardrails import detect_prompt_injection
from app.ingestion.chunker import chunk_text
from app.rag.generator import RagGenerator
from app.rag.vector_store import VectorStore

router = APIRouter()


class IngestRequest(BaseModel):
    source: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    chunk_size: int = Field(default=400, ge=50, le=2000)
    overlap: int = Field(default=50, ge=0, le=400)


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=3, ge=1, le=10)


@router.get("/health")
def health_check() -> dict:
    settings = get_settings()
    return {"status": "ok", "backend": settings.ai_backend}


@router.post("/ingest")
def ingest_document(req: IngestRequest) -> dict:
    settings = get_settings()
    store = VectorStore(settings)
    chunks = chunk_text(req.content, source=req.source, chunk_size=req.chunk_size, overlap=req.overlap)
    indexed = store.upsert_chunks(chunks)
    return {"source": req.source, "chunks_indexed": indexed}


@router.post("/ingest/file")
async def ingest_file(file: UploadFile = File(...)) -> dict:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")
    raw = await file.read()
    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Only UTF-8 text/markdown files are supported.") from exc

    if not content.strip():
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    settings = get_settings()
    store = VectorStore(settings)
    chunks = chunk_text(content, source=file.filename)
    indexed = store.upsert_chunks(chunks)
    return {"source": file.filename, "chunks_indexed": indexed}


@router.post("/chat")
def chat(req: ChatRequest) -> dict:
    if detect_prompt_injection(req.query):
        raise HTTPException(status_code=400, detail="Potential prompt injection detected.")

    settings = get_settings()
    store = VectorStore(settings)
    generator = RagGenerator(settings)

    contexts = store.search(req.query, top_k=req.top_k)
    result = generator.generate(req.query, contexts)
    return {
        "query": req.query,
        "answer": result["answer"],
        "citations": result["citations"],
        "retrieved_chunks": len(contexts),
    }
