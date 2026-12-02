from fastapi import APIRouter, Depends
from services.api.app.database import get_db
from services.api.app.dependencies import get_current_claims
from services.api.app.retrieval import retrieve
from services.api.app.schemas import ChatTurnRequest, ChatTurnResponse, CitationResponse
from sqlalchemy.orm import Session

router = APIRouter(prefix="/chat", tags=["chat"])
INSUFFICIENT_EVIDENCE_MESSAGE = (
    "I don't have enough evidence in the approved SOPs to answer that safely."
)
SIMILARITY_THRESHOLD = 0.65


def _fallback_answer(message: str, citations: list[CitationResponse]) -> str:
    if not citations:
        return INSUFFICIENT_EVIDENCE_MESSAGE
    evidence = " ".join(
        f"{citation.snippet} [{citation.title}, {citation.version_tag}]"
        for citation in citations
    )
    return f"Based on the approved SOP evidence: {evidence}"


def _gemini_answer(message: str, citations: list[CitationResponse]) -> str | None:
    import os

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    try:
        from google import genai

        context = "\n\n".join(
            f"[{citation.title} / {citation.version_tag} / {citation.section}] {citation.snippet}"
            for citation in citations
        )
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=(
                "Answer only from the approved SOP evidence below. "
                "If evidence is insufficient, say so. "
                f"\nQuestion: {message}\nEvidence:\n{context}"
            ),
        )
        return response.text.strip() if response.text else None
    except Exception:
        return None


@router.post("/turn", response_model=ChatTurnResponse)
def chat_turn(
    payload: ChatTurnRequest,
    claims: dict[str, str] = Depends(get_current_claims),
    db: Session = Depends(get_db),
) -> ChatTurnResponse:
    matches = retrieve(db, claims["org_id"], payload.message)
    if not matches or matches[0][2] < SIMILARITY_THRESHOLD:
        return ChatTurnResponse(
            answer=INSUFFICIENT_EVIDENCE_MESSAGE,
            insufficient_evidence=True,
            citations=[],
        )
    citations = [
        CitationResponse(
            doc_id=document.id,
            title=document.title,
            version_tag=document.version_tag,
            section=chunk.section,
            snippet=chunk.text,
            score=round(score, 4),
        )
        for chunk, document, score in matches
        if score >= SIMILARITY_THRESHOLD
    ]
    answer = _gemini_answer(payload.message, citations) or _fallback_answer(
        payload.message, citations
    )
    return ChatTurnResponse(
        answer=answer, insufficient_evidence=False, citations=citations
    )
