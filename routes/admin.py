from datetime import date
from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from db import get_db
from routes.auth import admin_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


def validate_event_form(form):
    """Validate event form fields and return (cleaned_data, error_message)."""
    title = form.get("title", "").strip()
    description = form.get("description", "").strip()
    event_date_str = form.get("date", "").strip()
    venue = form.get("venue", "").strip()
    seat_limit_str = form.get("seat_limit", "").strip()
    deadline_str = form.get("deadline", "").strip()

    data = {
        "title": title,
        "description": description,
        "date": event_date_str,
        "venue": venue,
        "seat_limit": seat_limit_str,
        "deadline": deadline_str,
    }

    if not all([title, description, event_date_str, venue, seat_limit_str, deadline_str]):
        return data, "All fields are required."

    try:
        event_date = date.fromisoformat(event_date_str)
    except ValueError:
        return data, "Event date must be a valid YYYY-MM-DD date."

    try:
        deadline = date.fromisoformat(deadline_str)
    except ValueError:
        return data, "Registration deadline must be a valid YYYY-MM-DD date."

    if deadline > event_date:
        return data, "Registration deadline cannot be after the event date."

    try:
        seat_limit = int(seat_limit_str)
    except ValueError:
        return data, "Seat limit must be a whole number."

    if seat_limit <= 0:
        return data, "Seat limit must be greater than zero."

    data["seat_limit"] = seat_limit
    return data, None


@bp.route("/events")
@admin_required
def list_events():
    """Show all events with their current registration count."""
    db = get_db()
    events = db.execute(
        """
        SELECT e.*, COUNT(r.id) AS registered_count
        FROM events e
        LEFT JOIN registrations r ON r.event_id = e.id
        GROUP BY e.id
        ORDER BY e.date DESC
        """
    ).fetchall()

    summary = {
        "events": len(events),
        "registrations": db.execute("SELECT COUNT(*) AS c FROM registrations").fetchone()["c"],
        "attendance": db.execute("SELECT COUNT(*) AS c FROM registrations WHERE attended = 1").fetchone()["c"],
        "certificates": db.execute("SELECT COUNT(*) AS c FROM certificates").fetchone()["c"],
    }

    return render_template("admin/events.html", events=events, summary=summary)


@bp.route("/events/new", methods=("GET", "POST"))
@admin_required
def create_event():
    """Create a new college event."""
    form_data = {
        "title": "",
        "description": "",
        "date": "",
        "venue": "",
        "seat_limit": "",
        "deadline": "",
    }

    if request.method == "POST":
        form_data, error = validate_event_form(request.form)
        if error is None:
            db = get_db()
            db.execute(
                """
                INSERT INTO events (title, description, date, venue, seat_limit, deadline)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    form_data["title"],
                    form_data["description"],
                    form_data["date"],
                    form_data["venue"],
                    form_data["seat_limit"],
                    form_data["deadline"],
                ),
            )
            db.commit()
            flash("Event created successfully.", "success")
            return redirect(url_for("admin.list_events"))
        flash(error, "error")

    return render_template(
        "admin/event_form.html",
        form_data=form_data,
        page_title="Create Event",
        submit_label="Create Event",
    )


@bp.route("/events/<int:event_id>/edit", methods=("GET", "POST"))
@admin_required
def edit_event(event_id):
    """Edit an existing event."""
    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if event is None:
        abort(404)

    form_data = dict(event)

    if request.method == "POST":
        form_data, error = validate_event_form(request.form)
        if error is None:
            current_count = db.execute(
                "SELECT COUNT(*) AS count FROM registrations WHERE event_id = ?",
                (event_id,),
            ).fetchone()["count"]

            if form_data["seat_limit"] < current_count:
                error = (
                    f"Seat limit cannot be less than the {current_count} "
                    "existing registration(s)."
                )
            else:
                db.execute(
                    """
                    UPDATE events
                    SET title = ?, description = ?, date = ?, venue = ?,
                        seat_limit = ?, deadline = ?
                    WHERE id = ?
                    """,
                    (
                        form_data["title"],
                        form_data["description"],
                        form_data["date"],
                        form_data["venue"],
                        form_data["seat_limit"],
                        form_data["deadline"],
                        event_id,
                    ),
                )
                db.commit()
                flash("Event updated successfully.", "success")
                return redirect(url_for("admin.list_events"))

        flash(error, "error")

    return render_template(
        "admin/event_form.html",
        form_data=form_data,
        page_title="Edit Event",
        submit_label="Save Changes",
    )


@bp.route("/events/<int:event_id>/delete", methods=("POST",))
@admin_required
def delete_event(event_id):
    """Delete an event and its related registrations."""
    db = get_db()
    cursor = db.execute("DELETE FROM events WHERE id = ?", (event_id,))
    db.commit()

    if cursor.rowcount == 0:
        abort(404)

    flash("Event deleted.", "success")
    return redirect(url_for("admin.list_events"))


@bp.route("/events/<int:event_id>/registrations")
@admin_required
def view_registrations(event_id):
    """Show all students registered for an event with their attendance status."""
    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if event is None:
        abort(404)

    registrations = db.execute(
        """
        SELECT r.id AS registration_id, r.registered_on, r.attended,
               u.name, u.roll_no, u.email, c.cert_code
        FROM registrations r
        JOIN users u ON u.id = r.user_id
        LEFT JOIN certificates c ON c.registration_id = r.id
        WHERE r.event_id = ?
        ORDER BY u.roll_no ASC, u.name ASC
        """,
        (event_id,),
    ).fetchall()

    present_count = sum(1 for row in registrations if row["attended"] == 1)

    return render_template(
        "admin/registrations.html",
        event=event,
        registrations=registrations,
        present_count=present_count,
    )


@bp.route(
    "/events/<int:event_id>/registrations/<int:registration_id>/attendance",
    methods=("POST",),
)
@admin_required
def mark_attendance(event_id, registration_id):
    """Mark a single registration as present (1) or absent (0)."""
    status = request.form.get("attended", "")
    if status not in ("0", "1"):
        flash("Invalid attendance value.", "error")
        return redirect(url_for("admin.view_registrations", event_id=event_id))

    db = get_db()
    reg = db.execute(
        """
        SELECT r.id, u.name
        FROM registrations r
        JOIN users u ON u.id = r.user_id
        WHERE r.id = ? AND r.event_id = ?
        """,
        (registration_id, event_id),
    ).fetchone()
    if reg is None:
        abort(404)

    attended_value = int(status)
    db.execute(
        "UPDATE registrations SET attended = ? WHERE id = ?",
        (attended_value, registration_id),
    )
    db.commit()

    label = "present" if attended_value == 1 else "absent"
    flash(f"Marked {reg['name']} as {label}.", "success")
    return redirect(url_for("admin.view_registrations", event_id=event_id))
