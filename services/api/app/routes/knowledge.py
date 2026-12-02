import hashlib
from pathlib import PurePath

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from services.api.app.config import MAX_UPLOAD_BYTES
from services.api.app.database import get_db
from services.api.app.dependencies import get_current_claims, require_it_lead
from services.api.app.models import KnowledgeDocument
from services.api.app.retrieval import extract_text, index_document, reindex_org
from services.api.app.schemas import KnowledgeDocumentResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

router = APIRouter(prefix="/admin/knowledge", tags=["knowledge"])
CHUNK_SIZE = 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


async def read_upload(file: UploadFile) -> tuple[str, bytes]:
    digest = hashlib.sha256()
    content = bytearray()
    total_bytes = 0
    while chunk := await file.read(CHUNK_SIZE):
        total_bytes += len(chunk)
        if total_bytes > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File exceeds 25 MB",
            )
        digest.update(chunk)
        content.extend(chunk)
    return digest.hexdigest(), bytes(content)


@router.post("", response_model=KnowledgeDocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_knowledge(
    file: UploadFile = File(...),
    version_tag: str = Form(min_length=1, max_length=64),
    claims: dict[str, str] = Depends(require_it_lead),
    db: Session = Depends(get_db),
) -> KnowledgeDocument:
    filename = PurePath(file.filename or "").name
    if not filename or PurePath(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf, .docx, and .txt files are supported",
        )
    if not version_tag.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="version_tag is required"
        )
    sha256_hash, content = await read_upload(file)
    duplicate = (
        db.query(KnowledgeDocument)
        .filter(
            KnowledgeDocument.org_id == claims["org_id"],
            KnowledgeDocument.sha256_hash == sha256_hash,
        )
        .one_or_none()
    )
    if duplicate is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate SOP content")

    document = KnowledgeDocument(
        org_id=claims["org_id"],
        title=filename,
        sha256_hash=sha256_hash,
        version_tag=version_tag.strip(),
        status="validated",
        source_text=extract_text(filename, content),
    )
    db.add(document)
    try:
        db.commit()
        db.refresh(document)
        index_document(db, document)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Duplicate SOP content"
        ) from exc
    return document


@router.post("/reindex", status_code=status.HTTP_202_ACCEPTED)
def reindex_knowledge(
    claims: dict[str, str] = Depends(require_it_lead),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    return {"documents_reindexed": reindex_org(db, claims["org_id"])}


@router.get("", response_model=list[KnowledgeDocumentResponse])
def list_knowledge(
    claims: dict[str, str] = Depends(get_current_claims),
    db: Session = Depends(get_db),
) -> list[KnowledgeDocument]:
    return (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.org_id == claims["org_id"])
        .order_by(KnowledgeDocument.created_at.desc())
        .all()
    )
