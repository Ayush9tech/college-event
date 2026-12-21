from pathlib import Path
from db import get_db
from tests.conftest import add_event, add_user, login, logout


def test_attendance_certificate_and_verification_flow(app, client):
    add_user(app, "Admin", None, "admin@uptti.edu", "admin123", role="admin")
    add_user(app, "Aarav Sharma", "24CS001", "aarav@uptti.edu", "secret1", role="student")
    add_user(app, "Sneha Patel", "24CS002", "sneha@uptti.edu", "secret1", role="student")
    eid = add_event(app, title="Git Session", days_until_event=5, days_until_deadline=3, seat_limit=10)

    # Both students register
    login(client, "aarav@uptti.edu", "secret1")
    client.post(f"/events/{eid}/register")
    logout(client)
    login(client, "sneha@uptti.edu", "secret1")
    client.post(f"/events/{eid}/register")
    logout(client)

    with app.app_context():
        rows = get_db().execute("SELECT id, user_id FROM registrations ORDER BY id").fetchall()
        reg_aarav, reg_sneha = rows[0]["id"], rows[1]["id"]

    # Student cannot access attendance or certificate generation
    login(client, "aarav@uptti.edu", "secret1")
    assert client.get(f"/admin/events/{eid}/registrations").status_code == 403
    assert client.post(f"/admin/events/{eid}/certificates/generate").status_code == 403
    logout(client)

    # Admin marks only Aarav present
    login(client, "admin@uptti.edu", "admin123")
    resp = client.post(
        f"/admin/events/{eid}/registrations/{reg_aarav}/attendance",
        data={"attended": "maybe"},
        follow_redirects=True,
    )
    assert b"Invalid attendance value" in resp.data

    assert client.post(
        f"/admin/events/999/registrations/{reg_aarav}/attendance",
        data={"attended": "1"},
    ).status_code == 404

    resp = client.post(
        f"/admin/events/{eid}/registrations/{reg_aarav}/attendance",
        data={"attended": "1"},
        follow_redirects=True,
    )
    assert b"Marked Aarav Sharma as present" in resp.data

    # Generate certificates: only 1 should be issued (Aarav)
    resp = client.post(f"/admin/events/{eid}/certificates/generate", follow_redirects=True)
    assert b"Generated 1 certificate(s) successfully" in resp.data

    # Re-running does not create duplicates
    resp = client.post(f"/admin/events/{eid}/certificates/generate", follow_redirects=True)
    assert b"No new certificates to generate" in resp.data

    with app.app_context():
        certs = get_db().execute("SELECT cert_code, registration_id FROM certificates").fetchall()
        assert len(certs) == 1
        assert certs[0]["registration_id"] == reg_aarav
        cert_code = certs[0]["cert_code"]

    # Admin can download PDF
    pdf_resp = client.get(f"/certificates/{cert_code}/download")
    assert pdf_resp.status_code == 200
    assert pdf_resp.data[:4] == b"%PDF"
    logout(client)

    # Public verification works without login (case-insensitive)
    verify_ok = client.get(f"/verify?code={cert_code.lower()}")
    assert b"Valid Certificate" in verify_ok.data
    assert b"Aarav Sharma" in verify_ok.data
    assert b"Git Session" in verify_ok.data

    # Invalid and empty verification codes
    assert b"Invalid Certificate" in client.get("/verify?code=UPTTI-2026-BADCODE1").data
    assert b"Please enter a certificate ID" in client.get("/verify?code=").data

    # Absent student cannot download Aarav's certificate
    login(client, "sneha@uptti.edu", "secret1")
    assert client.get(f"/certificates/{cert_code}/download").status_code == 403
    assert b"Download PDF" not in client.get("/my-events").data
    logout(client)

    # Missing PDF file on disk is regenerated automatically on download
    pdf_path = Path(app.config["CERTIFICATES_DIR"]) / f"{cert_code}.pdf"
    pdf_path.unlink()
    assert not pdf_path.exists()

    login(client, "aarav@uptti.edu", "secret1")
    assert b"Download PDF" in client.get("/my-events").data
    pdf_resp = client.get(f"/certificates/{cert_code}/download")
    assert pdf_resp.status_code == 200
    assert pdf_resp.data[:4] == b"%PDF"
    assert pdf_path.exists()
    logout(client)

    # Revoking attendance invalidates download and public verification
    login(client, "admin@uptti.edu", "admin123")
    client.post(
        f"/admin/events/{eid}/registrations/{reg_aarav}/attendance",
        data={"attended": "0"},
    )
    logout(client)

    assert b"Invalid Certificate" in client.get(f"/verify?code={cert_code}").data
    login(client, "aarav@uptti.edu", "secret1")
    resp = client.get(f"/certificates/{cert_code}/download", follow_redirects=True)
    assert b"only available for students marked present" in resp.data
    assert reg_sneha != reg_aarav
