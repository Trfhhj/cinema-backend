def test_wishlist_empty(client, user_headers):
    r = client.get("/api/wishlist", headers=user_headers)
    assert r.status_code == 200
    assert r.json() == []


def test_wishlist_without_token(client):
    r = client.get("/api/wishlist")
    assert r.status_code == 401


def test_add_to_wishlist(client, movie_factory, user_headers):
    movie_id = movie_factory()
    r = client.post("/api/wishlist", params={"movie_id": movie_id}, headers=user_headers)
    assert r.status_code == 201


def test_add_to_wishlist_duplicate(client, movie_factory, user_headers):
    movie_id = movie_factory()
    client.post("/api/wishlist", params={"movie_id": movie_id}, headers=user_headers)
    r = client.post("/api/wishlist", params={"movie_id": movie_id}, headers=user_headers)
    assert r.status_code == 400


def test_add_unknown_movie_to_wishlist(client, user_headers):
    r = client.post("/api/wishlist", params={"movie_id": 99999}, headers=user_headers)
    assert r.status_code == 404


def test_purchased_movie_not_allowed(client, purchased_movie, user_headers):
    r = client.post("/api/wishlist", params={"movie_id": purchased_movie}, headers=user_headers)
    assert r.status_code == 400


def test_remove_from_wishlist(client, movie_factory, user_headers):
    movie_id = movie_factory()
    client.post("/api/wishlist", params={"movie_id": movie_id}, headers=user_headers)
    r = client.delete(f"/api/wishlist/{movie_id}", headers=user_headers)
    assert r.status_code == 204
    r = client.delete(f"/api/wishlist/{movie_id}", headers=user_headers)
    assert r.status_code == 404
