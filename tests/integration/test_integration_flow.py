def test_full_user_flow(client, movie_factory):
    # 1. Регистрация нового пользователя
    r = client.post(
        "/api/auth/register",
        json={
            "email": "flow@example.com",
            "password": "password123",
            "first_name": "Иван",
            "last_name": "Путешественник",
        },
    )
    assert r.status_code == 201

    # 2. Аутентификация — получаем JWT-токен
    r = client.post(
        "/api/auth/login",
        json={"email": "flow@example.com", "password": "password123"},
    )
    assert r.status_code == 200
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    # 3. Профиль: токен действителен, данные совпадают
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "flow@example.com"

    # 4. Администратор создаёт фильм для покупки
    movie_id = movie_factory()

    # 5. Пользователь добавляет фильм в корзину
    r = client.post("/api/cart/add", json={"movie_id": movie_id}, headers=headers)
    assert r.status_code == 201

    # 6. Оформление покупки
    r = client.post("/api/purchase", headers=headers)
    assert r.status_code == 201

    # 7. Корзина очистилась после покупки
    r = client.get("/api/cart", headers=headers)
    assert r.status_code == 200
    assert r.json() == []

    # 8. Фильм появился в личной библиотеке, доступ подтверждён
    r = client.get("/api/library", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 1

    r = client.get(f"/api/library/access/{movie_id}", headers=headers)
    assert r.status_code == 200

    # 9. Пользователь оценивает купленный фильм — рейтинг пересчитан
    r = client.post(
        "/api/ratings",
        json={"movie_id": movie_id, "rating": 5},
        headers=headers,
    )
    assert r.status_code == 201

    r = client.get(f"/api/ratings/movies/{movie_id}")
    assert r.status_code == 200
    assert r.json()["average_rating"] == 5.0
    assert r.json()["total_ratings"] == 1

    # 10. Подписка: изначально отсутствует
    r = client.get("/api/subscription", headers=headers)
    assert r.status_code == 404

    # 11. Оформление подписки
    r = client.post("/api/subscription", headers=headers)
    assert r.status_code == 201
    assert r.json()["is_active"] is True

    # 12. Подписка видна в профиле
    r = client.get("/api/subscription", headers=headers)
    assert r.status_code == 200

    # 13. Отмена подписки
    r = client.delete("/api/subscription", headers=headers)
    assert r.status_code == 204

    # 14. После отмены подписки снова нет
    r = client.get("/api/subscription", headers=headers)
    assert r.status_code == 404

    
def test_flow_selective_purchase(client, movie_factory):
    """Сценарий: пользователь покупает фильмы из корзины частями"""
    # 1. Регистрация и вход
    r = client.post(
        "/api/auth/register",
        json={
            "email": "selective@example.com",
            "password": "password123",
            "first_name": "Анна",
            "last_name": "Экономная",
        },
    )
    assert r.status_code == 201

    r = client.post(
        "/api/auth/login",
        json={"email": "selective@example.com", "password": "password123"},
    )
    assert r.status_code == 200
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    # 2. Три фильма в корзину
    movie_ids = [movie_factory(), movie_factory(), movie_factory()]
    for mid in movie_ids:
        r = client.post("/api/cart/add", json={"movie_id": mid}, headers=headers)
        assert r.status_code == 201

    # 3. Покупаем только первый — остальные остаются в корзине
    r = client.post(
        "/api/purchase/items",
        json={"movie_ids": [movie_ids[0]]},
        headers=headers,
    )
    assert r.status_code == 201
    assert r.json()["purchased_movie_ids"] == [movie_ids[0]]
    assert r.json()["left_in_cart"] == movie_ids[1:]

    # 4. В библиотеке один фильм, в корзине — два
    r = client.get("/api/library", headers=headers)
    assert [m["id"] for m in r.json()] == [movie_ids[0]]
    r = client.get("/api/cart", headers=headers)
    assert [i["movie_id"] for i in r.json()] == movie_ids[1:]

    # 5. Докупаем остальную корзину целиком
    r = client.post("/api/purchase", headers=headers)
    assert r.status_code == 201

    # 6. В библиотеке все три фильма, корзина пуста
    r = client.get("/api/library", headers=headers)
    assert sorted(m["id"] for m in r.json()) == movie_ids
    r = client.get("/api/cart", headers=headers)
    assert r.json() == []


def test_flow_buy_now(client, movie_factory):
    """Сценарий: покупка в один клик прямо из каталога, минуя корзину"""
    # 1. Регистрация и вход
    r = client.post(
        "/api/auth/register",
        json={
            "email": "impulsive@example.com",
            "password": "password123",
            "first_name": "Пётр",
            "last_name": "Импульсивный",
        },
    )
    assert r.status_code == 201

    r = client.post(
        "/api/auth/login",
        json={"email": "impulsive@example.com", "password": "password123"},
    )
    assert r.status_code == 200
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    # 2. Фильм в каталоге, корзина пуста — покупаем напрямую
    movie_id = movie_factory()

    r = client.post(f"/api/movies/{movie_id}/buy", headers=headers)
    assert r.status_code == 201
    assert r.json()["movie_id"] == movie_id

    # 3. Фильм в библиотеке, корзина так и осталась пустой
    r = client.get("/api/library", headers=headers)
    assert movie_id in [m["id"] for m in r.json()]
    r = client.get("/api/cart", headers=headers)
    assert r.json() == []

    # 4. Покупка отражается в истории
    r = client.get("/api/purchase/history", headers=headers)
    assert r.status_code == 200
    assert any(p["movie_id"] == movie_id for p in r.json())

    # 5. Повторная покупка того же фильма — ошибка
    r = client.post(f"/api/movies/{movie_id}/buy", headers=headers)
    assert r.status_code == 400
