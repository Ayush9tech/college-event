from datetime import date, timedelta
from werkzeug.security import generate_password_hash
from app import create_app
from db import get_db


def seed_data():
    """Insert sample admin, students, events, and registrations."""
    app = create_app()
    with app.app_context():
        db = get_db()

        users = [
            ("Admin User", None, "admin@uptti.edu", "admin123", "admin"),
            ("Aarav Sharma", "24CS001", "aarav@uptti.edu", "student123", "student"),
            ("Priya Verma", "24CS002", "priya@uptti.edu", "student123", "student"),
            ("Rohan Gupta", "24CS003", "rohan@uptti.edu", "student123", "student"),
            ("Sneha Patel", "24CS004", "sneha@uptti.edu", "student123", "student"),
        ]

        for name, roll_no, email, password, role in users:
            db.execute(
                """
                INSERT OR IGNORE INTO users (name, roll_no, email, password_hash, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, roll_no, email, generate_password_hash(password), role),
            )

        today = date.today()
        events = [
            (
                "Python Bootcamp",
                "Hands-on workshop covering Python basics, scripting, and Flask.",
                (today + timedelta(days=10)).isoformat(),
                "Seminar Hall A",
                30,
                (today + timedelta(days=7)).isoformat(),
            ),
            (
                "Web Dev Hackathon",
                "One-day team event to build simple web apps solving campus problems.",
                (today + timedelta(days=20)).isoformat(),
                "Computer Lab 2",
                40,
                (today + timedelta(days=15)).isoformat(),
            ),
            (
                "Git & GitHub Session",
                "Past introductory session on version control and collaboration.",
                (today - timedelta(days=5)).isoformat(),
                "Auditorium",
                50,
                (today - timedelta(days=7)).isoformat(),
            ),
        ]

        for title, description, event_date, venue, seat_limit, deadline in events:
            existing = db.execute(
                "SELECT id FROM events WHERE title = ? AND date = ?",
                (title, event_date),
            ).fetchone()
            if not existing:
                db.execute(
                    """
                    INSERT INTO events (title, description, date, venue, seat_limit, deadline)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (title, description, event_date, venue, seat_limit, deadline),
                )

        db.commit()

        # Fetch IDs to link sample registrations
        def user_id(email):
            row = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            return row["id"] if row else None

        def event_id(title):
            row = db.execute("SELECT id FROM events WHERE title = ?", (title,)).fetchone()
            return row["id"] if row else None

        registrations = [
            ("aarav@uptti.edu", "Python Bootcamp", today.isoformat(), 0),
            ("priya@uptti.edu", "Python Bootcamp", today.isoformat(), 0),
            ("aarav@uptti.edu", "Git & GitHub Session", (today - timedelta(days=8)).isoformat(), 1),
            ("rohan@uptti.edu", "Git & GitHub Session", (today - timedelta(days=8)).isoformat(), 1),
            ("sneha@uptti.edu", "Git & GitHub Session", (today - timedelta(days=8)).isoformat(), 0),
        ]

        for email, title, reg_date, attended in registrations:
            uid = user_id(email)
            eid = event_id(title)
            if uid and eid:
                db.execute(
                    """
                    INSERT OR IGNORE INTO registrations (user_id, event_id, registered_on, attended)
                    VALUES (?, ?, ?, ?)
                    """,
                    (uid, eid, reg_date, attended),
                )

        db.commit()
        print("Sample data inserted successfully.")


if __name__ == "__main__":
    seed_data()
