from datetime import datetime
from typing import Literal, Optional, List
from pydantic import BaseModel, Field


class Citation(BaseModel):
    source: str
    snippet: str
    publisher: Optional[str] = None
    title: Optional[str] = None
    review_date: Optional[str] = None
    section: Optional[str] = None
    version: Optional[int] = None
    evidence: Optional[str] = None
    relevance_score: Optional[float] = None


class ChatMessageSchema(BaseModel):
    id: Optional[str] = None
    role: str  # "user", "assistant", "system"
    content: str
    citations: List[Citation] = Field(default_factory=list)
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1500)
    conversation_id: Optional[str] = None
    language: Literal["auto", "hi", "en", "hinglish"] = "auto"
    external_text: bool = False
    include_rag: bool = True


class ChatResponse(BaseModel):
    trace: list[str]
    conversation_id: str
    message: ChatMessageSchema
    disclaimer: str = "SkinFit AI provides educational wellness guidance, not clinical medical diagnoses."


class RAGIngestResponse(BaseModel):
    status: str
    documents_ingested: int
    chunks_created: int
    vector_store: str
    message: str
