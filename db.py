import sqlite3
from flask import current_app, g


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    roll_no TEXT UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('student', 'admin')) DEFAULT 'student'
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    date TEXT NOT NULL,
    venue TEXT NOT NULL,
    seat_limit INTEGER NOT NULL CHECK(seat_limit > 0),
    deadline TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS registrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    event_id INTEGER NOT NULL,
    registered_on TEXT NOT NULL,
    attended INTEGER NOT NULL CHECK(attended IN (0, 1)) DEFAULT 0,
    UNIQUE(user_id, event_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (event_id) REFERENCES events (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS certificates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cert_code TEXT NOT NULL UNIQUE,
    registration_id INTEGER NOT NULL UNIQUE,
    issued_on TEXT NOT NULL,
    FOREIGN KEY (registration_id) REFERENCES registrations (id) ON DELETE CASCADE
);
"""


def get_db():
    """Return a SQLite connection for the current request, reusing it if open."""
    if "db" not in g:
        conn = sqlite3.connect(current_app.config["DATABASE_PATH"])
        # Return rows that can be accessed by column name like dicts
        conn.row_factory = sqlite3.Row
        # Enable foreign key constraints (disabled by default in SQLite)
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(exception=None):
    """Close the database connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create all database tables if they do not already exist."""
    db = get_db()
    db.executescript(SCHEMA_SQL)
    db.commit()


def init_app(app):
    """Register database teardown and CLI command on the Flask app."""
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command():
        init_db()
        print("Database initialized.")
