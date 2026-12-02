"""Local SOP extraction, indexing, and org-scoped retrieval."""

import io
import json
import math
import re
from collections import Counter
from collections.abc import Iterable
from typing import Any
from zipfile import ZipFile

from services.api.app.models import KnowledgeChunk, KnowledgeDocument
from sqlalchemy.orm import Session

TOKEN_RE = re.compile(r"[A-Za-z0-9]{2,}")
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "can",
    "do",
    "does",
    "for",
    "how",
    "i",
    "in",
    "is",
    "it",
    "me",
    "of",
    "on",
    "the",
    "to",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
}
ACTIVE_STATUSES = {"active", "validated"}
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_sentence_model: Any | None = None
_sentence_model_loaded = False


def _tokens(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text) if token.lower() not in STOPWORDS]


def extract_text(filename: str, content: bytes) -> str:
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix in {"txt", "md", "csv"}:
        return content.decode("utf-8", errors="replace")
    if suffix == "docx":
        with ZipFile(io.BytesIO(content)) as archive:
            xml = archive.read("word/document.xml").decode("utf-8", errors="replace")
        paragraphs = re.findall(r"<w:t[^>]*>(.*?)</w:t>|<w:p[ >]", xml)
        return " ".join(item[0] for item in paragraphs if item[0]).replace("&amp;", "&")
    if suffix == "pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            return content.decode("utf-8", errors="ignore")
    return content.decode("utf-8", errors="replace")


def chunk_text(text: str, max_chars: int = 1200) -> list[tuple[str, str]]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n|\r\n", text) if part.strip()]
    if not paragraphs and text.strip():
        paragraphs = [text.strip()]
    chunks: list[tuple[str, str]] = []
    section = "General"
    current: list[str] = []
    current_size = 0
    for paragraph in paragraphs:
        if len(paragraph) < 120 and (paragraph.endswith(":") or paragraph.isupper()):
            section = paragraph[:255]
            continue
        if current and current_size + len(paragraph) + 1 > max_chars:
            chunks.append((section, " ".join(current)))
            current, current_size = [], 0
        current.append(paragraph)
        current_size += len(paragraph) + 1
    if current:
        chunks.append((section, " ".join(current)))
    return chunks


def _load_sentence_model() -> Any | None:
    global _sentence_model, _sentence_model_loaded
    if _sentence_model_loaded:
        return _sentence_model
    _sentence_model_loaded = True
    try:
        from sentence_transformers import SentenceTransformer

        _sentence_model = SentenceTransformer(EMBEDDING_MODEL_NAME, local_files_only=True)
    except Exception:
        _sentence_model = None
    return _sentence_model


def _tfidf_vectors(texts: Iterable[str]) -> list[dict[str, float]]:
    token_lists = [_tokens(text) for text in texts]
    document_frequency: Counter[str] = Counter()
    for tokens in token_lists:
        document_frequency.update(set(tokens))
    total = max(len(token_lists), 1)
    vectors: list[dict[str, float]] = []
    for tokens in token_lists:
        counts = Counter(tokens)
        vector = {
            term: (count / len(tokens)) * math.log((1 + total) / (1 + document_frequency[term])) + 1
            for term, count in counts.items()
        }
        norm = math.sqrt(sum(value * value for value in vector.values())) or 1
        vectors.append({term: value / norm for term, value in vector.items()})
    return vectors


def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    return sum(value * right.get(term, 0.0) for term, value in left.items())


def _normalize(vector: dict[str, float]) -> dict[str, float]:
    norm = math.sqrt(sum(value * value for value in vector.values())) or 1
    return {term: value / norm for term, value in vector.items()}


def _sentence_cosine(left: list[float], right: list[float]) -> float:
    denominator = math.sqrt(sum(value * value for value in left)) * math.sqrt(
        sum(value * value for value in right)
    )
    return (
        sum(a * b for a, b in zip(left, right, strict=False)) / denominator
        if denominator
        else 0.0
    )


def index_document(db: Session, document: KnowledgeDocument) -> None:
    db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == document.id).delete(
        synchronize_session=False
    )
    if not document.source_text or document.status not in ACTIVE_STATUSES:
        db.flush()
        return
    parts = chunk_text(document.source_text)
    model = _load_sentence_model()
    if model is not None:
        vectors = model.encode([text for _, text in parts], normalize_embeddings=True).tolist()
        embeddings = [{"kind": "sentence", "vector": vector} for vector in vectors]
    else:
        embeddings = [
            {"kind": "tfidf", "vector": vector}
            for vector in _tfidf_vectors(text for _, text in parts)
        ]
    db.add_all(
        KnowledgeChunk(
            document_id=document.id,
            org_id=document.org_id,
            chunk_index=index,
            section=section,
            text=text,
            embedding_json=json.dumps(embedding),
        )
        for index, ((section, text), embedding) in enumerate(zip(parts, embeddings, strict=False))
    )
    db.flush()


def reindex_org(db: Session, org_id: str) -> int:
    documents = db.query(KnowledgeDocument).filter(KnowledgeDocument.org_id == org_id).all()
    for document in documents:
        index_document(db, document)
    db.commit()
    return len(documents)


def retrieve(
    db: Session, org_id: str, query: str, limit: int = 4
) -> list[tuple[KnowledgeChunk, KnowledgeDocument, float]]:
    rows = (
        db.query(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .filter(
            KnowledgeChunk.org_id == org_id,
            KnowledgeDocument.org_id == org_id,
            KnowledgeDocument.status.in_(ACTIVE_STATUSES),
        )
        .all()
    )
    if not rows:
        return []
    parsed = [(chunk, document, json.loads(chunk.embedding_json)) for chunk, document in rows]
    sentence_rows = [row for row in parsed if row[2].get("kind") == "sentence"]
    model = _load_sentence_model() if sentence_rows else None
    if model is not None and len(sentence_rows) == len(parsed):
        query_vector = model.encode([query], normalize_embeddings=True)[0].tolist()
        scored = [
            (chunk, document, _sentence_cosine(query_vector, embedding["vector"]))
            for chunk, document, embedding in parsed
        ]
    else:
        vectors = [embedding["vector"] for _, _, embedding in parsed]
        query_vector = _tfidf_vectors([query])[0]
        scored = []
        for (chunk, document, _), vector in zip(parsed, vectors, strict=False):
            focused_query = _normalize(
                {term: value for term, value in query_vector.items() if term in vector}
            )
            focused_document = _normalize(
                {term: value for term, value in vector.items() if term in query_vector}
            )
            cosine = _cosine(focused_query, focused_document)
            coverage = len(focused_document) / max(len(query_vector), 1)
            scored.append((chunk, document, (cosine + coverage) / 2))
    return sorted(scored, key=lambda item: item[2], reverse=True)[:limit]
