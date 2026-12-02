from collections.abc import Generator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from services.api.app.database import Base, get_db
from services.api.app.main import app
from services.api.app.security import create_access_token, decode_access_token
from services.api.app.seed import seed_demo_users
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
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


def login(client: TestClient, email: str, password: str) -> str:
    response = client.post("/auth/session", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def upload(client: TestClient, token: str, filename: str, content: bytes, version: str = "v1"):
    return client.post(
        "/admin/knowledge",
        headers={"Authorization": f"Bearer {token}"},
        data={"version_tag": version},
        files={"file": (filename, content, "application/octet-stream")},
    )


def test_health_and_login_issue_role_org_claims(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {
        "status": "ok",
        "service": "resolveops-api",
        "slice": "slice-1-fr001-fr005",
    }

    token = login(client, "lead@acme.demo", "DemoLead123!")
    claims = decode_access_token(token)
    assert claims["org_id"] == "org_alpha"
    assert claims["role"] == "ROLE_IT_LEAD"


def test_t1_valid_upload_returns_201_and_validated_status(client: TestClient) -> None:
    token = login(client, "lead@acme.demo", "DemoLead123!")
    response = upload(client, token, "approved.pdf", b"approved procedure")
    assert response.status_code == 201
    assert response.json()["status"] == "validated"
    assert response.json()["sha256_hash"] == (
        "6afb3f3048cd152a4d9a1abcc9c7fe1d4dee856c14c15329c369c583ca0edf61"
    )
    assert response.json()["org_id"] == "org_alpha"


def test_t2_rejects_invalid_file_and_missing_version(client: TestClient) -> None:
    token = login(client, "lead@acme.demo", "DemoLead123!")
    invalid_file = upload(client, token, "notes.exe", b"plain text")
    assert invalid_file.status_code == 400
    missing_version = client.post(
        "/admin/knowledge",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("approved.pdf", b"valid content", "application/pdf")},
    )
    assert missing_version.status_code == 422


def test_t3_unauthenticated_upload_returns_401(client: TestClient) -> None:
    response = client.post(
        "/admin/knowledge",
        data={"version_tag": "v1"},
        files={"file": ("approved.pdf", b"content", "application/pdf")},
    )
    assert response.status_code == 401


def test_t4_l1_forbidden_and_other_tenant_sees_no_rows(client: TestClient) -> None:
    lead_token = login(client, "lead@acme.demo", "DemoLead123!")
    assert upload(client, lead_token, "alpha.pdf", b"alpha").status_code == 201

    l1_token = login(client, "l1@acme.demo", "DemoL1User123!")
    denied = upload(client, l1_token, "l1.pdf", b"not allowed")
    assert denied.status_code == 403

    beta_token = login(client, "lead@beta.demo", "DemoBeta123!")
    beta_rows = client.get("/admin/knowledge", headers={"Authorization": f"Bearer {beta_token}"})
    assert beta_rows.status_code == 200
    assert beta_rows.json() == []
    assert (
        client.get("/admin/knowledge", headers={"Authorization": f"Bearer {l1_token}"}).json()[0][
            "org_id"
        ]
        == "org_alpha"
    )


def test_t5_duplicate_sha256_returns_409(client: TestClient) -> None:
    token = login(client, "lead@acme.demo", "DemoLead123!")
    first = upload(client, token, "first.pdf", b"same bytes")
    duplicate = upload(client, token, "renamed.docx", b"same bytes", "v2")
    assert first.status_code == 201
    assert duplicate.status_code == 409


def test_t6_database_errors_return_503(client: TestClient) -> None:
    def broken_db() -> Generator[Session, None, None]:
        raise OperationalError("simulated", {}, RuntimeError("database unavailable"))
        yield

    app.dependency_overrides[get_db] = broken_db
    token = create_access_token(user_id="user", org_id="org_alpha", role="ROLE_IT_LEAD")
    response = client.get("/admin/knowledge", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 503


def test_initial_migration_creates_expected_tables() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    config = Config("alembic.ini")
    with engine.connect() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        from sqlalchemy import inspect

        assert set(Base.metadata.tables).issubset(set(inspect(connection).get_table_names()))
    engine.dispose()
