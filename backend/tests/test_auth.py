def test_register_new_user(client):
    response = client.post("/auth/register", json={
        "email": "testuser@example.com",
        "password": "TestPass123!",
        "full_name": "Test User",
        "role": "patient",
    })
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_register_duplicate_email_fails(client):
    payload = {
        "email": "dup@example.com",
        "password": "TestPass123!",
        "full_name": "Dup User",
        "role": "patient",
    }
    client.post("/auth/register", json=payload)
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 400


def test_login_success(client):
    client.post("/auth/register", json={
        "email": "loginuser@example.com",
        "password": "TestPass123!",
        "full_name": "Login User",
        "role": "patient",
    })
    response = client.post("/auth/login", json={
        "email": "loginuser@example.com",
        "password": "TestPass123!",
    })
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password_fails(client):
    client.post("/auth/register", json={
        "email": "wrongpass@example.com",
        "password": "CorrectPass123!",
        "full_name": "Wrong Pass User",
        "role": "patient",
    })
    response = client.post("/auth/login", json={
        "email": "wrongpass@example.com",
        "password": "IncorrectPass",
    })
    assert response.status_code == 401
def test_email_case_insensitive_registration_and_login(client):
    # Register with an uppercase email
    register_response = client.post(
        "/auth/register",
        json={
            "email": "CaseTest@Example.com",
            "password": "TestPass123!",
            "full_name": "Case Test",
            "role": "patient",
        },
    )
    assert register_response.status_code == 200, register_response.text

    # The same email with different capitalization must not create a duplicate account
    duplicate_response = client.post(
        "/auth/register",
        json={
            "email": "casetest@example.com",
            "password": "TestPass123!",
            "full_name": "Case Test Duplicate",
            "role": "patient",
        },
    )
    assert duplicate_response.status_code in (400, 409), duplicate_response.text

    # Login using lowercase email
    login_response = client.post(
        "/auth/login",
        json={
            "email": "casetest@example.com",
            "password": "TestPass123!",
        },
    )
    assert login_response.status_code == 200, login_response.text
    assert "access_token" in login_response.json()

def test_login_rate_limit_blocks_sixth_attempt(client):
    responses = []

    for _ in range(6):
        response = client.post(
            "/auth/login",
            json={
                "email": "ratelimit@example.com",
                "password": "WrongPass123",
            },
        )
        responses.append(response.status_code)

    # The first five attempts should not be rate-limited
    assert all(status != 429 for status in responses[:5]), responses

    # The sixth attempt should be blocked
    assert responses[5] == 429, responses

def test_forged_forwarded_for_does_not_change_client_ip(client):
    from starlette.requests import Request
    from app.routes.auth import get_client_ip

    def make_request(headers):
        scope = {
            "type": "http",
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/auth/login",
            "raw_path": b"/auth/login",
            "query_string": b"",
            "headers": [
                (key.lower().encode(), value.encode())
                for key, value in headers.items()
            ],
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
        }
        return Request(scope)

    # With no forwarded header, the direct client IP is used.
    direct_ip = get_client_ip(make_request({}))

    # A client-supplied header containing only one fake IP
    # should not override the direct client address.
    forged_ip = get_client_ip(
        make_request({"X-Forwarded-For": "203.0.113.77"})
    )

    assert forged_ip == direct_ip, (
        f"Forged header changed client IP: {direct_ip} -> {forged_ip}"
    )
