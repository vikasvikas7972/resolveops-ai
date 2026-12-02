from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SessionRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class SessionResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class KnowledgeDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    org_id: str
    title: str
    sha256_hash: str
    version_tag: str
    status: str
    created_at: datetime


class ChatTurnRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class CitationResponse(BaseModel):
    doc_id: str
    title: str
    version_tag: str
    section: str
    snippet: str
    score: float


class ChatTurnResponse(BaseModel):
    answer: str
    insufficient_evidence: bool
    citations: list[CitationResponse]
