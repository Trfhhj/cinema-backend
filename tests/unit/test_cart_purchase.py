
from app.models import Movie
from conftest import TestingSessionLocal


def test_cart_empty(client, user_headers):
    r = client.get("/api/cart", headers=user_headers)
    assert r.status_code == 200
    assert r.json() == []


def test_cart_without_token(client):
    r = client.get("/api/cart")
    assert r.status_code == 401


def test_add_to_cart(client, movie_factory, user_headers):
    movie_id = movie_factory()
    r = client.post("/api/cart/add", json={"movie_id": movie_id}, headers=user_headers)
    assert r.status_code == 201


def test_add_to_cart_duplicate(client, movie_factory, user_headers):
    movie_id = movie_factory()
    client.post("/api/cart/add", json={"movie_id": movie_id}, headers=user_headers)
    r = client.post("/api/cart/add", json={"movie_id": movie_id}, headers=user_headers)
    assert r.status_code == 400


def test_add_unknown_movie(client, user_headers):
    r = client.post("/api/cart/add", json={"movie_id": 99999}, headers=user_headers)
    assert r.status_code == 404


def test_add_unavailable_movie_to_cart(client, movie_factory, user_headers):
    """Нельзя добавить в корзину фильм, недоступный для покупки."""
    movie_id = movie_factory()

    db = TestingSessionLocal()
    try:
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        assert movie is not None
        movie.is_available_for_purchase = False
        db.commit()
    finally:
        db.close()

    r = client.post(
        "/api/cart/add",
        json={"movie_id": movie_id},
        headers=user_headers,
    )

    assert r.status_code == 400
    assert r.json()["detail"] == "Фильм недоступен для покупки"


def test_cart_after_add(client, movie_factory, user_headers):
    movie_id = movie_factory()
    client.post("/api/cart/add", json={"movie_id": movie_id}, headers=user_headers)
    r = client.get("/api/cart", headers=user_headers)
    assert len(r.json()) == 1


def test_purchase_flow(client, movie_factory, user_headers):
    movie_id = movie_factory()
    client.post("/api/cart/add", json={"movie_id": movie_id}, headers=user_headers)
    r = client.post("/api/purchase", headers=user_headers)
    assert r.status_code == 201
    r = client.get("/api/cart", headers=user_headers)
    assert r.json() == []


def test_purchase_empty_cart(client, user_headers):
    r = client.post("/api/purchase", headers=user_headers)
    assert r.status_code == 400


def test_repurchase_owned_movie(client, purchased_movie, user_headers):
    client.post("/api/cart/add", json={"movie_id": purchased_movie}, headers=user_headers)
    r = client.post("/api/purchase", headers=user_headers)
    assert r.status_code == 400


def test_purchase_history(client, purchased_movie, user_headers):
    r = client.get("/api/purchase/history", headers=user_headers)
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_purchase_history_without_token(client):
    r = client.get("/api/purchase/history")
    assert r.status_code == 401


# Выборочная покупка

def test_purchase_selected_items(client, movie_factory, user_headers):
    """Куплен один из двух фильмов в корзине, второй остался"""
    movie1 = movie_factory()
    movie2 = movie_factory()
    client.post("/api/cart/add", json={"movie_id": movie1}, headers=user_headers)
    client.post("/api/cart/add", json={"movie_id": movie2}, headers=user_headers)

    r = client.post(
        "/api/purchase/items",
        json={"movie_ids": [movie1]},
        headers=user_headers,
    )
    assert r.status_code == 201
    data = r.json()
    assert data["purchased_movie_ids"] == [movie1]
    assert data["left_in_cart"] == [movie2]

    # Купленный — в библиотеке, второй — всё ещё в корзине
    r = client.get("/api/library", headers=user_headers)
    assert [m["id"] for m in r.json()] == [movie1]
    r = client.get("/api/cart", headers=user_headers)
    assert [i["movie_id"] for i in r.json()] == [movie2]


def test_purchase_selected_not_in_cart(client, user_headers):
    """Покупка фильма, которого нет в корзине, — ошибка"""
    r = client.post("/api/purchase/items", json={"movie_ids": [99999]}, headers=user_headers)
    assert r.status_code == 400


def test_purchase_selected_without_token(client):
    r = client.post("/api/purchase/items", json={"movie_ids": [1]})
    assert r.status_code == 401


def test_purchase_selected_empty_list(client, user_headers):
    r = client.post("/api/purchase/items", json={"movie_ids": []}, headers=user_headers)
    assert r.status_code == 422


# --- Быстрая покупка: POST /api/movies/{movie_id}/buy ---

def test_buy_movie_directly(client, movie_factory, user_headers):
    """Покупка в один клик — лицензия создаётся, фильм в библиотеке"""
    movie_id = movie_factory()
    r = client.post(f"/api/movies/{movie_id}/buy", headers=user_headers)
    assert r.status_code == 201
    assert r.json()["movie_id"] == movie_id

    r = client.get("/api/library", headers=user_headers)
    assert movie_id in [m["id"] for m in r.json()]

def test_buy_unavailable_movie(client, movie_factory, user_headers):
    """Нельзя купить фильм, недоступный для продажи."""
    movie_id = movie_factory()

    db = TestingSessionLocal()
    try:
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        assert movie is not None
        movie.is_available_for_purchase = False
        db.commit()
    finally:
        db.close()

    r = client.post(
        f"/api/movies/{movie_id}/buy",
        headers=user_headers,
    )

    assert r.status_code == 400
    assert r.json()["detail"] == "Фильм недоступен для покупки"


def test_buy_movie_twice(client, movie_factory, user_headers):
    """Повторная покупка того же фильма — 400"""
    movie_id = movie_factory()
    client.post(f"/api/movies/{movie_id}/buy", headers=user_headers)
    r = client.post(f"/api/movies/{movie_id}/buy", headers=user_headers)
    assert r.status_code == 400


def test_buy_unknown_movie(client, user_headers):
    r = client.post("/api/movies/99999/buy", headers=user_headers)
    assert r.status_code == 404


def test_buy_movie_removes_from_cart(client, movie_factory, user_headers):
    """Купленный напрямую фильм исчезает из корзины, если там лежал"""
    movie_id = movie_factory()
    client.post("/api/cart/add", json={"movie_id": movie_id}, headers=user_headers)
    client.post(f"/api/movies/{movie_id}/buy", headers=user_headers)

    r = client.get("/api/cart", headers=user_headers)
    assert r.json() == []


def test_buy_movie_without_token(client):
    r = client.post("/api/movies/1/buy")
    assert r.status_code == 401
