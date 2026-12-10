import os
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.auth import get_password_hash
from app.database import Base, get_db
from app.main import app
from app.models import User

TEST_DB = "./test.db"

test_engine = create_engine(
    f"sqlite:///{TEST_DB}",
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def test_database():
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    Base.metadata.create_all(bind=test_engine)
    yield
    test_engine.dispose()
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def admin_user(test_database):
    db = TestingSessionLocal()
    admin = User(
        email="admin@example.com",
        password_hash=get_password_hash("adminpass123"),
        first_name="Admin",
        last_name="Adminov",
        is_admin=True,
    )
    db.add(admin)
    db.commit()
    db.close()


@pytest.fixture
def user_credentials():
    suffix = uuid.uuid4().hex[:8]
    return {
        "email": f"user_{suffix}@example.com",
        "password": "password123",
        "first_name": "Иван",
        "last_name": "Иванов",
    }


@pytest.fixture
def user_headers(client, user_credentials):
    client.post("/api/auth/register", json=user_credentials)
    r = client.post(
        "/api/auth/login",
        json={
            "email": user_credentials["email"],
            "password": user_credentials["password"],
        },
    )
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client, admin_user):
    r = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "adminpass123"},
    )
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def movie_factory(client, admin_headers):
    created = []

    def create(**overrides):
        payload = {
            "title": f"Тестовый фильм {len(created)}",
            "description": "Создан автотестом",
            "genre": "Фантастика",
            "price": 199.99,
            "currency": "RUB",
        }
        payload.update(overrides)
        r = client.post("/api/admin/movies", json=payload, headers=admin_headers)
        assert r.status_code == 201, r.text
        created.append(r.json()["id"])
        return r.json()["id"]

    return create


@pytest.fixture
def purchased_movie(client, user_headers, movie_factory):
    movie_id = movie_factory()
    client.post("/api/cart/add", json={"movie_id": movie_id}, headers=user_headers)
    r = client.post("/api/purchase", headers=user_headers)
    assert r.status_code == 201, r.text
    return movie_id
