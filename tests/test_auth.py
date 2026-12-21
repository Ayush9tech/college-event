from tests.conftest import add_user, login, logout


def test_register_login_logout_normal(client):
    resp = client.post(
        "/register",
        data={
            "name": "Aarav Sharma",
            "roll_no": "24cs001",
            "email": "AARAV@UPTTI.EDU",
            "password": "password1",
            "confirm_password": "password1",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Registration successful" in resp.data

    # Email lookup should work case-insensitively
    resp = login(client, "aarav@uptti.edu", "password1")
    assert b"Welcome back, Aarav Sharma" in resp.data

    resp = logout(client)
    assert b"You have been logged out" in resp.data


def test_register_validation_invalid_cases(app, client):
    add_user(app, "Existing", "24CS010", "exist@uptti.edu", "secret1")

    cases = [
        # Empty fields
        {"name": "", "roll_no": "24CS011", "email": "a@uptti.edu", "password": "secret1", "confirm_password": "secret1", "msg": b"All fields are required"},
        # Invalid email
        {"name": "Test", "roll_no": "24CS011", "email": "not-an-email", "password": "secret1", "confirm_password": "secret1", "msg": b"valid email"},
        # Password mismatch
        {"name": "Test", "roll_no": "24CS011", "email": "b@uptti.edu", "password": "secret1", "confirm_password": "secret2", "msg": b"do not match"},
        # Duplicate email
        {"name": "Test", "roll_no": "24CS012", "email": "exist@uptti.edu", "password": "secret1", "confirm_password": "secret1", "msg": b"email already exists"},
        # Duplicate roll number
        {"name": "Test", "roll_no": "24cs010", "email": "new@uptti.edu", "password": "secret1", "confirm_password": "secret1", "msg": b"roll number already exists"},
    ]

    for case in cases:
        msg = case.pop("msg")
        resp = client.post("/register", data=case)
        assert msg in resp.data


def test_password_length_boundary(client):
    # 5 characters rejected
    resp = client.post(
        "/register",
        data={
            "name": "Short Pass",
            "roll_no": "24CS020",
            "email": "short@uptti.edu",
            "password": "12345",
            "confirm_password": "12345",
        },
    )
    assert b"at least 6 characters" in resp.data

    # Exactly 6 characters accepted
    resp = client.post(
        "/register",
        data={
            "name": "Exact Pass",
            "roll_no": "24CS021",
            "email": "exact@uptti.edu",
            "password": "123456",
            "confirm_password": "123456",
        },
        follow_redirects=True,
    )
    assert b"Registration successful" in resp.data


def test_login_invalid_credentials(app, client):
    add_user(app, "Student", "24CS030", "stu@uptti.edu", "secret1")

    assert b"Invalid email or password" in login(client, "stu@uptti.edu", "wrongpass").data
    assert b"Invalid email or password" in login(client, "nobody@uptti.edu", "secret1").data
