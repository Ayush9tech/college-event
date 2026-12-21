import functools
import re
from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from db import get_db

bp = Blueprint("auth", __name__)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(email):
    """Check whether an email address matches a basic user@domain.tld format."""
    return bool(EMAIL_PATTERN.match(email))


@bp.before_app_request
def load_logged_in_user():
    """Load the logged-in user row into g.user before each request."""
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
    else:
        db = get_db()
        g.user = db.execute(
            "SELECT id, name, roll_no, email, role FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()


def login_required(view):
    """Redirect unauthenticated visitors to the login page."""

    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please log in first.", "error")
            return redirect(url_for("auth.login"))
        return view(**kwargs)

    return wrapped_view


def admin_required(view):
    """Allow access only to logged-in admin users."""

    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please log in first.", "error")
            return redirect(url_for("auth.login"))
        if g.user["role"] != "admin":
            flash("Admin access required.", "error")
            return render_template("index.html"), 403
        return view(**kwargs)

    return wrapped_view


@bp.route("/register", methods=("GET", "POST"))
def register():
    """Register a new student account."""
    if g.user is not None:
        return redirect(url_for("home"))

    form_data = {"name": "", "roll_no": "", "email": ""}

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        roll_no = request.form.get("roll_no", "").strip().upper()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        form_data = {"name": name, "roll_no": roll_no, "email": email}
        error = None

        if not name or not roll_no or not email or not password or not confirm_password:
            error = "All fields are required."
        elif not is_valid_email(email):
            error = "Please enter a valid email address."
        elif len(password) < 6:
            error = "Password must be at least 6 characters long."
        elif password != confirm_password:
            error = "Passwords do not match."

        if error is None:
            db = get_db()
            existing_email = db.execute(
                "SELECT id FROM users WHERE email = ?", (email,)
            ).fetchone()
            existing_roll = db.execute(
                "SELECT id FROM users WHERE roll_no = ?", (roll_no,)
            ).fetchone()

            if existing_email:
                error = "An account with this email already exists."
            elif existing_roll:
                error = "An account with this roll number already exists."
            else:
                db.execute(
                    """
                    INSERT INTO users (name, roll_no, email, password_hash, role)
                    VALUES (?, ?, ?, ?, 'student')
                    """,
                    (name, roll_no, email, generate_password_hash(password)),
                )
                db.commit()
                flash("Registration successful. Please log in.", "success")
                return redirect(url_for("auth.login"))

        flash(error, "error")

    return render_template("auth/register.html", form_data=form_data)


@bp.route("/login", methods=("GET", "POST"))
def login():
    """Log in an existing student or admin."""
    if g.user is not None:
        return redirect(url_for("home"))

    email = ""

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        error = None

        if not email or not password:
            error = "Email and password are required."
        elif not is_valid_email(email):
            error = "Please enter a valid email address."
        else:
            db = get_db()
            user = db.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()

            if user is None or not check_password_hash(user["password_hash"], password):
                error = "Invalid email or password."
            else:
                session.clear()
                session["user_id"] = user["id"]
                flash(f"Welcome back, {user['name']}.", "success")
                return redirect(url_for("home"))

        flash(error, "error")

    return render_template("auth/login.html", email=email)


@bp.route("/logout", methods=("POST",))
def logout():
    """Clear the current user session and log out."""
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
