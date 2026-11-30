from services.api.app.models import Organization, User
from services.api.app.security import hash_password
from sqlalchemy.orm import Session

DEMO_USERS = (
    ("org_alpha", "Acme Demo", "lead@acme.demo", "DemoLead123!", "ROLE_IT_LEAD"),
    ("org_alpha", "Acme Demo", "l1@acme.demo", "DemoL1User123!", "ROLE_L1_USER"),
    ("org_beta", "Beta Demo", "lead@beta.demo", "DemoBeta123!", "ROLE_IT_LEAD"),
)


def seed_demo_users(db: Session) -> None:
    organizations: dict[str, Organization] = {}
    for org_id, name, _, _, _ in DEMO_USERS:
        if org_id not in organizations:
            organization = db.get(Organization, org_id)
            if organization is None:
                organization = Organization(id=org_id, name=name)
                db.add(organization)
                db.flush()
            organizations[org_id] = organization

    for org_id, _, email, password, role in DEMO_USERS:
        user = db.query(User).filter(User.email == email).one_or_none()
        if user is None:
            db.add(
                User(
                    org_id=org_id,
                    email=email,
                    password_hash=hash_password(password),
                    role=role,
                )
            )
    db.commit()
