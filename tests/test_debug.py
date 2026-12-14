import hashlib


def test_etag_is_md5_of_text(client):
    response = client.get("/debug/etag", params={"text": "hello"})
    assert response.status_code == 200
    assert response.json() == {"etag": hashlib.md5(b"hello").hexdigest()}


def test_debug_requires_api_key(anonymous_client):
    response = anonymous_client.get("/debug/etag", params={"text": "hello"})
    assert response.status_code == 401


def test_dangerous_debug_endpoints_are_gone(client):
    for path in ("/debug/ping", "/debug/calc", "/debug/admin"):
        assert client.get(path).status_code == 404