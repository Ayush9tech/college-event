import sys
from datetime import date, timedelta
from pathlib import Path
import pytest
from werkzeug.security import generate_password_hash

# Add project root to import path so `pytest` works directly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from db import get_db


@pytest.fixture
def app(tmp_path):
    """Create a fresh Flask app with an isolated SQLite DB and certificate folder."""
    db_path = tmp_path / "test.db"
    cert_dir = tmp_path / "certificates"
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "DATABASE_PATH": str(db_path),
            "CERTIFICATES_DIR": str(cert_dir),
            "BASE_URL": "http://127.0.0.1:5000",
        }
    )
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


def add_user(app, name, roll_no, email, password, role="student"):
    with app.app_context():
        db = get_db()
        cur = db.execute(
            """
            INSERT INTO users (name, roll_no, email, password_hash, role)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, roll_no, email, generate_password_hash(password), role),
        )
        db.commit()
        return cur.lastrowid


def add_event(app, title="Python Workshop", days_until_event=10, days_until_deadline=7, seat_limit=2):
    today = date.today()
    with app.app_context():
        db = get_db()
        cur = db.execute(
            """
            INSERT INTO events (title, description, date, venue, seat_limit, deadline)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                "Sample description",
                (today + timedelta(days=days_until_event)).isoformat(),
                "Seminar Hall A",
                seat_limit,
                (today + timedelta(days=days_until_deadline)).isoformat(),
            ),
        )
        db.commit()
        return cur.lastrowid


def login(client, email, password):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def logout(client):
    return client.post("/logout", follow_redirects=True)
