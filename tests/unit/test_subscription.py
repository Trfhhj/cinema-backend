def test_get_subscription_without_any(client, user_headers):
    r = client.get("/api/subscription", headers=user_headers)
    assert r.status_code == 404


def test_buy_subscription(client, user_headers):
    r = client.post("/api/subscription", headers=user_headers)
    assert r.status_code == 201
    assert r.json()["plan"] == "monthly"
    assert r.json()["is_active"] is True


def test_buy_subscription_twice(client, user_headers):
    client.post("/api/subscription", headers=user_headers)
    r = client.post("/api/subscription", headers=user_headers)
    assert r.status_code == 400


def test_get_active_subscription(client, user_headers):
    client.post("/api/subscription", headers=user_headers)
    r = client.get("/api/subscription", headers=user_headers)
    assert r.status_code == 200


def test_catalog_without_subscription(client, user_headers):
    r = client.get("/api/subscription/catalog", headers=user_headers)
    assert r.status_code == 403


def test_catalog_with_subscription(client, user_headers):
    client.post("/api/subscription", headers=user_headers)
    r = client.get("/api/subscription/catalog", headers=user_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_cancel_subscription(client, user_headers):
    client.post("/api/subscription", headers=user_headers)
    r = client.delete("/api/subscription", headers=user_headers)
    assert r.status_code == 204
    r = client.get("/api/subscription", headers=user_headers)
    assert r.status_code == 404


def test_cancel_twice(client, user_headers):
    client.post("/api/subscription", headers=user_headers)
    client.delete("/api/subscription", headers=user_headers)
    r = client.delete("/api/subscription", headers=user_headers)
    assert r.status_code == 404


def test_renew_without_subscription(client, user_headers):
    r = client.post("/api/subscription/renew", headers=user_headers)
    assert r.status_code == 404


def test_renew_active_subscription(client, user_headers):
    client.post("/api/subscription", headers=user_headers)
    r = client.post("/api/subscription/renew", headers=user_headers)
    assert r.status_code == 200
    assert "продлена" in r.json()["message"]


def test_renew_cancelled_subscription(client, user_headers):
    client.post("/api/subscription", headers=user_headers)
    client.delete("/api/subscription", headers=user_headers)
    r = client.post("/api/subscription/renew", headers=user_headers)
    assert r.status_code == 200
    assert "реактивирована" in r.json()["message"]


def test_subscription_without_token(client):
    r = client.get("/api/subscription")
    assert r.status_code == 401

def test_buy_subscription_invalid_plan(client, user_headers):
    r = client.post(
        "/api/subscription",
        params={"plan": "weekly"},
        headers=user_headers,
    )
    assert r.status_code == 422
