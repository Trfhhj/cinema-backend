def test_library_empty(client, user_headers):
    r = client.get("/api/library", headers=user_headers)
    assert r.status_code == 200
    assert r.json() == []


def test_library_after_purchase(client, purchased_movie, user_headers):
    r = client.get("/api/library", headers=user_headers)
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_access_to_purchased(client, purchased_movie, user_headers):
    r = client.get(f"/api/library/access/{purchased_movie}", headers=user_headers)
    assert r.status_code == 200


def test_access_to_not_purchased(client, movie_factory, user_headers):
    movie_id = movie_factory()
    r = client.get(f"/api/library/access/{movie_id}", headers=user_headers)
    assert r.status_code == 404


def test_access_unknown_movie(client, user_headers):
    r = client.get("/api/library/access/99999", headers=user_headers)
    assert r.status_code == 404


def test_rate_purchased_movie(client, purchased_movie, user_headers):
    r = client.post(
        "/api/ratings",
        json={"movie_id": purchased_movie, "rating": 5},
        headers=user_headers,
    )
    assert r.status_code == 201


def test_rate_not_purchased_forbidden(client, movie_factory, user_headers):
    movie_id = movie_factory()
    r = client.post(
        "/api/ratings",
        json={"movie_id": movie_id, "rating": 5},
        headers=user_headers,
    )
    assert r.status_code == 403


def test_rate_out_of_range(client, purchased_movie, user_headers):
    for value in (0, 6, 10):
        r = client.post(
            "/api/ratings",
            json={"movie_id": purchased_movie, "rating": value},
            headers=user_headers,
        )
        assert r.status_code == 422


def test_rate_update_recalculates(client, purchased_movie, user_headers):
    client.post("/api/ratings", json={"movie_id": purchased_movie, "rating": 5}, headers=user_headers)
    r = client.post("/api/ratings", json={"movie_id": purchased_movie, "rating": 4}, headers=user_headers)
    assert r.status_code in (200, 201)
    r = client.get(f"/api/ratings/movies/{purchased_movie}")
    assert r.status_code == 200
    assert r.json()["average_rating"] == 4.0


def test_rate_public_view(client, purchased_movie, user_headers):
    client.post("/api/ratings", json={"movie_id": purchased_movie, "rating": 5}, headers=user_headers)
    r = client.get(f"/api/ratings/movies/{purchased_movie}")
    assert r.status_code == 200
    assert r.json()["total_ratings"] == 1


def test_delete_rating(client, purchased_movie, user_headers):
    client.post("/api/ratings", json={"movie_id": purchased_movie, "rating": 5}, headers=user_headers)
    r = client.delete(f"/api/ratings/movies/{purchased_movie}", headers=user_headers)
    assert r.status_code == 204
    r = client.delete(f"/api/ratings/movies/{purchased_movie}", headers=user_headers)
    assert r.status_code == 404
