from datetime import datetime, timedelta

from app.models import Subscription
from conftest import TestingSessionLocal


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


def test_catalog_with_expired_subscription(client, user_headers):
    """Просроченная подписка не должна давать доступ к каталогу."""
    # Сначала оформляем подписку
    client.post("/api/subscription", headers=user_headers)

    # Делаем срок действия подписки истёкшим
    db = TestingSessionLocal()
    try:
        sub = db.query(Subscription).order_by(Subscription.id.desc()).first()
        assert sub is not None

        sub.expires_at = datetime.now() - timedelta(days=1)
        db.commit()
        subscription_id = sub.id
    finally:
        db.close()

    # Проверяем, что доступ к каталогу запрещён
    r = client.get("/api/subscription/catalog", headers=user_headers)

    assert r.status_code == 403
    assert r.json()["detail"] == "Подписка истекла"

    # Проверяем, что подписка автоматически деактивирована
    db = TestingSessionLocal()
    try:
        sub = db.query(Subscription).filter(
            Subscription.id == subscription_id
        ).first()

        assert sub is not None
        assert sub.is_active is False
    finally:
        db.close()



def test_buy_new_subscription_deactivates_expired_one(client, user_headers):
    """При покупке новой подписки старая истёкшая подписка деактивируется."""
    # Оформляем первую подписку
    first_response = client.post(
        "/api/subscription",
        headers=user_headers
    )
    assert first_response.status_code == 201
    first_subscription_id = first_response.json()["id"]

    # Делаем первую подписку истёкшей
    db = TestingSessionLocal()
    try:
        old_sub = db.query(Subscription).filter(
            Subscription.id == first_subscription_id
        ).first()

        assert old_sub is not None
        old_sub.expires_at = datetime.now() - timedelta(days=1)
        db.commit()
    finally:
        db.close()

    # Покупаем новую подписку
    second_response = client.post(
        "/api/subscription",
        headers=user_headers
    )

    assert second_response.status_code == 201
    assert second_response.json()["id"] != first_subscription_id
    assert second_response.json()["is_active"] is True

    # Проверяем, что старая подписка деактивирована
    db = TestingSessionLocal()
    try:
        old_sub = db.query(Subscription).filter(
            Subscription.id == first_subscription_id
        ).first()

        assert old_sub is not None
        assert old_sub.is_active is False
    finally:
        db.close()
