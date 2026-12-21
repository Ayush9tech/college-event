from datetime import date, timedelta
from tests.conftest import add_event, add_user, login, logout


def test_admin_routes_require_admin_role(app, client):
    add_user(app, "Student", "24CS001", "stu@uptti.edu", "secret1", role="student")

    # Guest redirected to login
    assert client.get("/admin/events").status_code == 302

    # Student gets 403
    login(client, "stu@uptti.edu", "secret1")
    assert client.get("/admin/events").status_code == 403
    assert client.post("/admin/events/new", data={}).status_code == 403


def test_admin_event_crud_and_boundary(app, client):
    add_user(app, "Admin", None, "admin@uptti.edu", "admin123", role="admin")
    login(client, "admin@uptti.edu", "admin123")

    today = date.today()
    event_date = (today + timedelta(days=5)).isoformat()

    # Invalid: deadline after event date
    resp = client.post(
        "/admin/events/new",
        data={
            "title": "Bad Dates",
            "description": "Desc",
            "date": event_date,
            "deadline": (today + timedelta(days=6)).isoformat(),
            "venue": "Hall A",
            "seat_limit": "10",
        },
    )
    assert b"deadline cannot be after" in resp.data

    # Invalid: seat limit 0
    resp = client.post(
        "/admin/events/new",
        data={
            "title": "Zero Seats",
            "description": "Desc",
            "date": event_date,
            "deadline": event_date,
            "venue": "Hall A",
            "seat_limit": "0",
        },
    )
    assert b"greater than zero" in resp.data

    # Invalid: non-numeric seat limit
    resp = client.post(
        "/admin/events/new",
        data={
            "title": "Text Seats",
            "description": "Desc",
            "date": event_date,
            "deadline": event_date,
            "venue": "Hall A",
            "seat_limit": "abc",
        },
    )
    assert b"whole number" in resp.data

    # Boundary: deadline equal to event date is allowed
    resp = client.post(
        "/admin/events/new",
        data={
            "title": "Boundary Event",
            "description": "Desc",
            "date": event_date,
            "deadline": event_date,
            "venue": "Hall A",
            "seat_limit": "5",
        },
        follow_redirects=True,
    )
    assert b"Event created successfully" in resp.data
    assert b"Boundary Event" in resp.data

    # Edit
    resp = client.post(
        "/admin/events/1/edit",
        data={
            "title": "Renamed Event",
            "description": "Desc",
            "date": event_date,
            "deadline": event_date,
            "venue": "Hall B",
            "seat_limit": "5",
        },
        follow_redirects=True,
    )
    assert b"Event updated successfully" in resp.data
    assert b"Renamed Event" in resp.data

    # Delete
    resp = client.post("/admin/events/1/delete", follow_redirects=True)
    assert b"Event deleted" in resp.data
    assert b"Renamed Event" not in resp.data

    # Missing event returns 404
    assert client.post("/admin/events/999/delete").status_code == 404
    assert client.get("/admin/events/999/edit").status_code == 404


def test_student_registration_rules_and_boundaries(app, client):
    add_user(app, "Admin", None, "admin@uptti.edu", "admin123", role="admin")
    add_user(app, "S1", "24CS001", "s1@uptti.edu", "secret1", role="student")
    add_user(app, "S2", "24CS002", "s2@uptti.edu", "secret1", role="student")

    # Boundary: deadline is today, 1 seat available
    eid_today = add_event(app, title="Last Day Event", days_until_event=2, days_until_deadline=0, seat_limit=1)
    # Invalid: deadline passed yesterday
    eid_closed = add_event(app, title="Closed Event", days_until_event=5, days_until_deadline=-1, seat_limit=10)

    # Admin cannot register
    login(client, "admin@uptti.edu", "admin123")
    assert b"Only student accounts" in client.post(f"/events/{eid_today}/register", follow_redirects=True).data
    logout(client)

    # Student 1 registers on the exact deadline day for the last seat
    login(client, "s1@uptti.edu", "secret1")
    resp = client.post(f"/events/{eid_today}/register", follow_redirects=True)
    assert b"Successfully registered for Last Day Event" in resp.data
    assert b"Last Day Event" in client.get("/my-events").data

    # Duplicate registration blocked
    assert b"already registered" in client.post(f"/events/{eid_today}/register", follow_redirects=True).data

    # Past deadline blocked
    assert b"deadline for this event has passed" in client.post(f"/events/{eid_closed}/register", follow_redirects=True).data
    logout(client)

    # Seat full blocked for Student 2
    login(client, "s2@uptti.edu", "secret1")
    assert b"seats for this event are full" in client.post(f"/events/{eid_today}/register", follow_redirects=True).data


def test_edit_seat_limit_cannot_go_below_registrations(app, client):
    add_user(app, "Admin", None, "admin@uptti.edu", "admin123", role="admin")
    add_user(app, "S1", "24CS001", "s1@uptti.edu", "secret1", role="student")
    add_user(app, "S2", "24CS002", "s2@uptti.edu", "secret1", role="student")
    eid = add_event(app, title="Full Check", days_until_event=5, days_until_deadline=3, seat_limit=3)

    login(client, "s1@uptti.edu", "secret1")
    client.post(f"/events/{eid}/register")
    logout(client)
    login(client, "s2@uptti.edu", "secret1")
    client.post(f"/events/{eid}/register")
    logout(client)

    today = date.today()
    login(client, "admin@uptti.edu", "admin123")
    resp = client.post(
        f"/admin/events/{eid}/edit",
        data={
            "title": "Full Check",
            "description": "Sample description",
            "date": (today + timedelta(days=5)).isoformat(),
            "deadline": (today + timedelta(days=3)).isoformat(),
            "venue": "Seminar Hall A",
            "seat_limit": "1",
        },
    )
    assert b"cannot be less than the 2" in resp.data

    # Boundary: equal to current count (2) is allowed
    resp = client.post(
        f"/admin/events/{eid}/edit",
        data={
            "title": "Full Check",
            "description": "Sample description",
            "date": (today + timedelta(days=5)).isoformat(),
            "deadline": (today + timedelta(days=3)).isoformat(),
            "venue": "Seminar Hall A",
            "seat_limit": "2",
        },
        follow_redirects=True,
    )
    assert b"Event updated successfully" in resp.data
