
def test_purchase_cart_success(client, user_headers, movie_factory):
    movie_id = movie_factory(price=349.99, currency="RUB")

    add_response = client.post(
        "/api/cart/add",
        json={"movie_id": movie_id},
        headers=user_headers,
    )
    assert add_response.status_code == 201

    response = client.post("/api/purchase", headers=user_headers)

    assert response.status_code == 201
    assert response.json()["purchased_movie_ids"] == [movie_id]
    assert response.json()["total_count"] == 1

    history = client.get("/api/purchase/history", headers=user_headers)
    assert history.status_code == 200
    assert history.json()[0]["price"] == 349.99
    assert history.json()[0]["currency"] == "RUB"


def test_purchase_empty_cart(client, user_headers):
    response = client.post("/api/purchase", headers=user_headers)

    assert response.status_code == 400
    assert response.json()["detail"] == "Корзина пуста"



def test_purchase_already_owned_movie_from_cart(
    client, user_headers, purchased_movie
):
    import jwt
    from app.auth import SECRET_KEY
    from app.models import CartItem, User
    from conftest import TestingSessionLocal

    token = user_headers["Authorization"].split()[1]
    payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])

    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.email == payload["sub"]).first()

        db.add(CartItem(user_id=user.id, movie_id=purchased_movie))
        db.commit()
    finally:
        db.close()

    response = client.post("/api/purchase", headers=user_headers)

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Все фильмы из корзины уже есть в вашей библиотеке"
    )

    history = client.get("/api/purchase/history", headers=user_headers)
    assert len(history.json()) == 1



def test_purchase_already_owned_movie_directly(
    client, user_headers, purchased_movie
):
    response = client.post(
        f"/api/movies/{purchased_movie}/buy",
        headers=user_headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Фильм уже есть в вашей библиотеке"


def test_purchase_selected_items(
    client, user_headers, movie_factory
):
    first_movie = movie_factory()
    second_movie = movie_factory()
    third_movie = movie_factory()

    for movie_id in (first_movie, second_movie, third_movie):
        add_response = client.post(
            "/api/cart/add",
            json={"movie_id": movie_id},
            headers=user_headers,
        )
        assert add_response.status_code == 201

    response = client.post(
        "/api/purchase/items",
        json={"movie_ids": [first_movie, second_movie]},
        headers=user_headers,
    )

    assert response.status_code == 201
    assert set(response.json()["purchased_movie_ids"]) == {
        first_movie, second_movie
    }
    assert response.json()["total_count"] == 2
    assert response.json()["left_in_cart"] == [third_movie]


def test_purchase_selected_items_not_in_cart(client, user_headers, movie_factory):
    movie_id = movie_factory()

    response = client.post(
        "/api/purchase/items",
        json={"movie_ids": [movie_id]},
        headers=user_headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Выбранных фильмов нет в корзине"
