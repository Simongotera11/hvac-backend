import pytest


@pytest.mark.parametrize("method,path", [
    ("POST", "auth/login"), ("POST", "users/"),
    ("GET", "users/{}"), ("PUT", "users/{}"), ("DELETE", "users/{}"),
])
def test_legacy_routes_removed(client, method, path, test_user, auth_headers):
    for headers in ({}, auth_headers):
        assert client.open("/api/v1/" + path.format(test_user.id), method=method,
                           headers=headers).status_code == 404
