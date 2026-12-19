import pytest

BOOKS = "/api/v1/books"
BOOK = {"book_name": "clean code", "price": 29.90, "author": "robert martin", "genre": "tech"}


def test_crud(client, auth_header):
    created = client.post(BOOKS, json=BOOK, headers=auth_header)
    assert created.status_code == 201
    assert created.get_json()["book_name"] == "Clean Code"  # business rule
    url = f"{BOOKS}/{created.get_json()['id']}"

    assert client.get(url).get_json()["price"] == 29.9
    assert len(client.get(BOOKS).get_json()["items"]) == 1

    updated = client.put(url, json={**BOOK, "price": 10}, headers=auth_header)
    assert updated.get_json()["price"] == 10.0

    assert client.delete(url, headers=auth_header).status_code == 204
    assert client.get(url).status_code == 404


@pytest.mark.parametrize("method, url", [("post", BOOKS), ("put", f"{BOOKS}/1"), ("delete", f"{BOOKS}/1")])
def test_writes_need_a_token(client, method, url):
    assert getattr(client, method)(url, json=BOOK).status_code == 401


def test_duplicate_book(client, auth_header):
    client.post(BOOKS, json=BOOK, headers=auth_header)
    assert client.post(BOOKS, json=BOOK, headers=auth_header).status_code == 409


@pytest.mark.parametrize(
    "change",
    [{"price": -1}, {"price": 1.999}, {"book_name": "   "}, {"unknown": "field"}],
)
def test_invalid_body(client, auth_header, change):
    response = client.post(BOOKS, json={**BOOK, **change}, headers=auth_header)
    assert response.status_code == 400


def test_body_that_is_not_json(client, auth_header):
    response = client.post(BOOKS, data="nope", headers=auth_header)
    assert response.status_code == 400


def test_page_size_is_capped(client):
    assert client.get(f"{BOOKS}?limit=1000").status_code == 400


def test_unknown_route_uses_the_same_error_shape(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "not_found"
