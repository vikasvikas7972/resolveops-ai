from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from services.api.app.database import Base, get_db
from services.api.app.main import app
from services.api.app.models import KnowledgeDocument
from services.api.app.seed import seed_demo_users
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with test_session() as db:
        seed_demo_users(db)

    def override_get_db() -> Generator[Session, None, None]:
        with test_session() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def login(client: TestClient, email: str = "lead@acme.demo") -> str:
    password = "DemoBeta123!" if "beta" in email else "DemoLead123!"
    response = client.post("/auth/session", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def add_sop(
    client: TestClient, title: str, version: str, text: str, status: str = "validated"
) -> str:
    token = login(client)
    response = client.post(
        "/admin/knowledge",
        headers={"Authorization": f"Bearer {token}"},
        data={"version_tag": version},
        files={"file": (title, text.encode(), "application/pdf")},
    )
    assert response.status_code == 201
    doc_id = response.json()["id"]
    if status != "validated":
        db = next(app.dependency_overrides[get_db]())
        try:
            document = db.get(KnowledgeDocument, doc_id)
            assert document is not None
            document.status = status
            db.commit()
        finally:
            db.close()
    return doc_id


def ask(client: TestClient, message: str, token: str | None = None):
    return client.post(
        "/chat/turn",
        headers={"Authorization": f"Bearer {token or login(client)}"},
        json={"message": message},
    )


def test_rag_01_valid_cited_sop_reply(client: TestClient) -> None:
    add_sop(
        client,
        "account-reset.pdf",
        "2026.1",
        "Account reset: verify identity, then issue a temporary password.",
    )
    response = ask(client, "How do I perform an account reset?")
    assert response.status_code == 200
    body = response.json()
    assert body["insufficient_evidence"] is False
    assert body["citations"][0]["title"] == "account-reset.pdf"
    assert body["citations"][0]["version_tag"] == "2026.1"


def test_rag_02_retired_sop_is_excluded(client: TestClient) -> None:
    add_sop(
        client,
        "retired.pdf",
        "2025.1",
        "VPN retirement procedure: disable the legacy VPN.",
        "retired",
    )
    response = ask(client, "What is the VPN retirement procedure?")
    assert response.json()["insufficient_evidence"] is True
    assert response.json()["citations"] == []


def test_rag_03_conflicting_active_sops_are_both_visible(client: TestClient) -> None:
    add_sop(
        client,
        "old-policy.pdf",
        "2026.1",
        "Password reset policy: require manager approval before reset.",
    )
    add_sop(
        client,
        "new-policy.pdf",
        "2026.2",
        "Password reset policy: require identity verification before reset.",
    )
    response = ask(client, "What is the password reset policy?")
    body = response.json()
    assert body["insufficient_evidence"] is False
    assert {citation["title"] for citation in body["citations"]} == {
        "old-policy.pdf",
        "new-policy.pdf",
    }


def test_rag_04_out_of_bounds_query_returns_exact_fallback(client: TestClient) -> None:
    add_sop(
        client,
        "printer.pdf",
        "2026.1",
        "Printer setup: connect the USB cable and install the approved driver.",
    )
    response = ask(client, "How do I approve an international wire transfer?")
    assert response.json() == {
        "answer": "I don't have enough evidence in the approved SOPs to answer that safely.",
        "insufficient_evidence": True,
        "citations": [],
    }


def test_rag_05_cross_tenant_isolation(client: TestClient) -> None:
    add_sop(
        client,
        "acme-secret.pdf",
        "2026.1",
        "Acme-only server recovery code is ORANGE-FOX.",
    )
    beta_response = ask(
        client, "What is the server recovery code?", login(client, "lead@beta.demo")
    )
    assert beta_response.json()["insufficient_evidence"] is True
    assert "acme-secret.pdf" not in beta_response.text


def test_rag_06_updated_version_is_retrieved(client: TestClient) -> None:
    add_sop(client, "vpn.pdf", "2026.1", "VPN setup: use the legacy gateway at vpn-old.example.")
    add_sop(
        client,
        "vpn-new.pdf",
        "2026.2",
        "VPN setup: use the current gateway at vpn-current.example.",
    )
    response = ask(client, "What is the current VPN gateway for VPN setup?")
    citations = response.json()["citations"]
    assert response.json()["insufficient_evidence"] is False
    assert citations[0]["version_tag"] == "2026.2"
    assert "vpn-current.example" in response.json()["answer"]
