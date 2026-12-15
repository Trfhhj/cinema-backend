def test_register_success(client, user_credentials):
    r = client.post("/api/auth/register", json=user_credentials)
    assert r.status_code == 201
    assert r.json()["email"] == user_credentials["email"]
    assert "password" not in r.json()
    assert "password_hash" not in r.json()


def test_register_duplicate_email(client, user_credentials):
    client.post("/api/auth/register", json=user_credentials)
    r = client.post("/api/auth/register", json=user_credentials)
    assert r.status_code == 400


def test_register_missing_field(client):
    r = client.post("/api/auth/register", json={"email": "x@example.com"})
    assert r.status_code == 422


def test_login_success(client, user_credentials):
    client.post("/api/auth/register", json=user_credentials)
    r = client.post(
        "/api/auth/login",
        json={"email": user_credentials["email"], "password": user_credentials["password"]},
    )
    assert r.status_code == 200
    assert r.json()["access_token"]
    assert r.json()["user"]["email"] == user_credentials["email"]


def test_login_wrong_password(client, user_credentials):
    client.post("/api/auth/register", json=user_credentials)
    r = client.post(
        "/api/auth/login",
        json={"email": user_credentials["email"], "password": "wrongpass1"},
    )
    assert r.status_code == 401


def test_login_unknown_email(client):
    r = client.post(
        "/api/auth/login",
        json={"email": "ghost@example.com", "password": "password123"},
    )
    assert r.status_code == 401


def test_me_with_token(client, user_headers, user_credentials):
    r = client.get("/api/auth/me", headers=user_headers)
    assert r.status_code == 200
    assert r.json()["email"] == user_credentials["email"]



def test_me_without_token(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401


def test_me_with_invalid_token(client):
    r = client.get("/api/auth/me", headers={"Authorization": "Bearer fake.token.value"})
    assert r.status_code == 401



def test_register_normalizes_email_case(client, user_credentials):
    """Email при регистрации приводится к нижнему регистру."""
    credentials = user_credentials.copy()
    credentials["email"] = "User@Example.COM"

    r = client.post("/api/auth/register", json=credentials)

    assert r.status_code == 201
    assert r.json()["email"] == "user@example.com"


def test_register_normalizes_email_spaces(client, user_credentials):
    """Пробелы вокруг email при регистрации удаляются."""
    credentials = user_credentials.copy()
    original_email = credentials["email"]
    credentials["email"] = f"  {original_email}  "

    r = client.post("/api/auth/register", json=credentials)

    assert r.status_code == 201
    assert r.json()["email"] == original_email.lower()


def test_register_duplicate_email_different_case(client, user_credentials):
    """Нельзя зарегистрировать один email с разным регистром."""
    credentials = user_credentials.copy()
    credentials["email"] = credentials["email"].upper()

    first_response = client.post("/api/auth/register", json=credentials)
    assert first_response.status_code == 201

    credentials["email"] = credentials["email"].lower()
    second_response = client.post("/api/auth/register", json=credentials)

    assert second_response.status_code == 400


def test_login_normalizes_email(client, user_credentials):
    """Вход работает с email в другом регистре и с пробелами."""
    client.post("/api/auth/register", json=user_credentials)

    email = f"  {user_credentials['email'].upper()}  "

    r = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": user_credentials["password"]
        },
    )

    assert r.status_code == 200
    assert r.json()["access_token"]
