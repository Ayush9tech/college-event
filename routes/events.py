import sqlite3
from datetime import date
from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    url_for,
)
from db import get_db
from routes.auth import login_required

bp = Blueprint("events", __name__)


@bp.route("/events")
def list_events():
    """Show upcoming events with seat availability and registration status."""
    db = get_db()
    today_str = date.today().isoformat()

    events = db.execute(
        """
        SELECT e.*, COUNT(r.id) AS registered_count
        FROM events e
        LEFT JOIN registrations r ON r.event_id = e.id
        WHERE e.date >= ?
        GROUP BY e.id
        ORDER BY e.date ASC
        """,
        (today_str,),
    ).fetchall()

    registered_event_ids = set()
    if g.user is not None:
        rows = db.execute(
            "SELECT event_id FROM registrations WHERE user_id = ?",
            (g.user["id"],),
        ).fetchall()
        registered_event_ids = {row["event_id"] for row in rows}

    return render_template(
        "events/list.html",
        events=events,
        registered_event_ids=registered_event_ids,
        today=today_str,
    )


@bp.route("/events/<int:event_id>")
def event_detail(event_id):
    """Show full details for a single event (read-only view)."""
    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if event is None:
        abort(404)

    registered_count = db.execute(
        "SELECT COUNT(*) AS count FROM registrations WHERE event_id = ?",
        (event_id,),
    ).fetchone()["count"]

    is_registered = False
    if g.user is not None:
        existing = db.execute(
            "SELECT id FROM registrations WHERE user_id = ? AND event_id = ?",
            (g.user["id"], event_id),
        ).fetchone()
        is_registered = existing is not None

    return render_template(
        "events/detail.html",
        event=event,
        registered_count=registered_count,
        is_registered=is_registered,
        today=date.today().isoformat(),
    )


@bp.route("/events/<int:event_id>/register", methods=("POST",))
@login_required
def register_for_event(event_id):
    """Register the logged-in student for an event after rule checks."""
    if g.user["role"] != "student":
        flash("Only student accounts can register for events.", "error")
        return redirect(url_for("events.list_events"))

    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if event is None:
        abort(404)

    today_str = date.today().isoformat()
    if today_str > event["deadline"]:
        flash("Registration deadline for this event has passed.", "error")
        return redirect(url_for("events.list_events"))

    existing = db.execute(
        "SELECT id FROM registrations WHERE user_id = ? AND event_id = ?",
        (g.user["id"], event_id),
    ).fetchone()
    if existing:
        flash("You are already registered for this event.", "error")
        return redirect(url_for("events.list_events"))

    registered_count = db.execute(
        "SELECT COUNT(*) AS count FROM registrations WHERE event_id = ?",
        (event_id,),
    ).fetchone()["count"]
    if registered_count >= event["seat_limit"]:
        flash("Sorry, all seats for this event are full.", "error")
        return redirect(url_for("events.list_events"))

    try:
        db.execute(
            """
            INSERT INTO registrations (user_id, event_id, registered_on, attended)
            VALUES (?, ?, ?, 0)
            """,
            (g.user["id"], event_id, today_str),
        )
        db.commit()
    except sqlite3.IntegrityError:
        flash("You are already registered for this event.", "error")
        return redirect(url_for("events.list_events"))

    flash(f"Successfully registered for {event['title']}.", "success")
    return redirect(url_for("events.my_events"))


@bp.route("/my-events")
@login_required
def my_events():
    """List events the logged-in student has registered for."""
    db = get_db()
    registrations = db.execute(
        """
        SELECT r.id AS registration_id, r.registered_on, r.attended,
               e.title, e.date, e.venue, c.cert_code
        FROM registrations r
        JOIN events e ON e.id = r.event_id
        LEFT JOIN certificates c ON c.registration_id = r.id
        WHERE r.user_id = ?
        ORDER BY e.date DESC
        """,
        (g.user["id"],),
    ).fetchall()
    return render_template("events/my_events.html", registrations=registrations)
