from app.models import Movie
from conftest import TestingSessionLocal

def test_movies_list_public(client):
    r = client.get("/api/movies")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_movie_not_found(client):
    r = client.get("/api/movies/99999")
    assert r.status_code == 404


def test_search_returns_list(client, movie_factory):
    movie_factory(title="Интерстеллар")
    r = client.get("/api/movies/search", params={"query": "интер"})
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_search_no_results(client):
    r = client.get("/api/movies/search", params={"query": "абракадабра12345"})
    assert r.status_code == 200
    assert r.json() == []


def test_search_missing_query(client):
    r = client.get("/api/movies/search")
    assert r.status_code == 422


def test_admin_create_movie(client, admin_headers):
    r = client.post(
        "/api/admin/movies",
        json={
            "title": "Матрица",
            "description": "Классика",
            "genre": "Фантастика",
            "price": 349.99,
            "currency": "RUB",
            "is_available_in_subscription": True,
        },
        headers=admin_headers,
    )
    assert r.status_code == 201
    assert r.json()["currency"] == "RUB"


def test_admin_create_requires_admin(client, user_headers):
    r = client.post(
        "/api/admin/movies",
        json={"title": "Взлом", "price": 1.0},
        headers=user_headers,
    )
    assert r.status_code == 403


def test_admin_create_invalid_currency(client, admin_headers):
    r = client.post(
        "/api/admin/movies",
        json={"title": "Тест валюты", "price": 100.0, "currency": "BTC"},
        headers=admin_headers,
    )
    assert r.status_code == 422


def test_admin_update_movie(client, movie_factory, admin_headers):
    movie_id = movie_factory()
    r = client.put(
        f"/api/admin/movies/{movie_id}",
        json={"price": 249.99},
        headers=admin_headers,
    )
    assert r.status_code == 200
    assert r.json()["price"] == 249.99


def test_admin_delete_movie(client, movie_factory, admin_headers):
    movie_id = movie_factory()
    r = client.delete(f"/api/admin/movies/{movie_id}", headers=admin_headers)
    assert r.status_code == 204
    r = client.get(f"/api/movies/{movie_id}")
    assert r.status_code == 404


def test_search_does_not_return_video_url(client, movie_factory):
    """Поиск фильмов не должен раскрывать ссылку на видео."""
    movie_id = movie_factory(title="Защищённый фильм")

    # Заполняем ссылку на видео в базе данных
    db = TestingSessionLocal()
    try:
        movie = db.query(Movie).filter(Movie.id == movie_id).first()
        assert movie is not None

        movie.video_url = "https://example.com/protected-video.mp4"
        db.commit()
    finally:
        db.close()

    # Выполняем публичный поиск
    r = client.get(
        "/api/movies/search",
        params={"query": "Защищённый фильм"}
    )

    assert r.status_code == 200
    assert len(r.json()) == 1
    assert "video_url" not in r.json()[0]