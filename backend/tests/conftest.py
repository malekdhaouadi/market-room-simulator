import os

# IMPORTANT : /tmp est natif au conteneur (pas de bind mount Windows → pas de pb de permission)
os.environ["DATABASE_URL"] = "sqlite:////tmp/test_pif.db"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-prod"
os.environ["ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "60"
os.environ["RATE_LIMIT_ENABLED"] = "false"

import pytest
from fastapi.testclient import TestClient

from app import models  # noqa: F401
from app.database import Base, SessionLocal, engine, get_db
from app.main import app
from app.services.market import seed_default_assets
from app.services.stress import seed_stress_data


TEST_DB_PATH = "/tmp/test_pif.db"


@pytest.fixture
def db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    session = SessionLocal()
    seed_default_assets(session)
    seed_stress_data(session)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def regular_user(client):
    payload = {
        "nom": "Test User",
        "email": "user@test.com",
        "mot_de_passe": "password123",
    }
    r = client.post("/auth/register", json=payload)
    assert r.status_code == 201, r.text

    r = client.post(
        "/auth/login",
        data={"username": payload["email"], "password": payload["mot_de_passe"]},
    )
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"email": payload["email"], "password": payload["mot_de_passe"], "token": token}


@pytest.fixture
def admin_user(client, db):
    from app.models import Utilisateur
    from app.models.enums import Role

    payload = {
        "nom": "Admin User",
        "email": "admin@test.com",
        "mot_de_passe": "adminpass123",
    }
    r = client.post("/auth/register", json=payload)
    assert r.status_code == 201, r.text

    user = db.query(Utilisateur).filter(Utilisateur.email == payload["email"]).first()
    user.role = Role.ADMINISTRATEUR
    db.commit()

    r = client.post(
        "/auth/login",
        data={"username": payload["email"], "password": payload["mot_de_passe"]},
    )
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"email": payload["email"], "password": payload["mot_de_passe"], "token": token}


@pytest.fixture
def auth_headers(regular_user):
    return {"Authorization": f"Bearer {regular_user['token']}"}


@pytest.fixture
def admin_headers(admin_user):
    return {"Authorization": f"Bearer {admin_user['token']}"}

@pytest.fixture(autouse=True)
def reset_security_state():
    """
    Reset le lockout et le rate limiter entre chaque test.
    Sans ça, un test qui échoue au login bloque tous les suivants.
    """
    from app.services import login_lockout
    from app.core.limiter import limiter

    login_lockout._reset_all_for_tests()
    limiter.reset()
    yield
    login_lockout._reset_all_for_tests()
    limiter.reset()