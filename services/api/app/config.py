import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./resolveops_local.db")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "local-development-only-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = 60
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
ALLOWED_ROLES = {"ROLE_IT_LEAD", "ROLE_L1_USER"}
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
SEED_DEMO_USERS = os.getenv("SEED_DEMO_USERS", "true").lower() == "true"
