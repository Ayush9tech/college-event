from datetime import date
from pathlib import Path
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from certificate_utils import build_certificate_pdf, generate_cert_code
from db import get_db
from routes.auth import admin_required, login_required

bp = Blueprint("certificates", __name__)


def build_verify_url(cert_code):
    """Build the full public verification URL embedded in the QR code."""
    base_url = current_app.config["BASE_URL"].rstrip("/")
    return f"{base_url}/verify?code={cert_code}"


@bp.route("/admin/events/<int:event_id>/certificates/generate", methods=("POST",))
@admin_required
def generate_for_event(event_id):
    """Generate PDF certificates for all attended students who do not have one yet."""
    db = get_db()
    event = db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if event is None:
        abort(404)

    eligible = db.execute(
        """
        SELECT r.id AS registration_id, u.name AS student_name
        FROM registrations r
        JOIN users u ON u.id = r.user_id
        LEFT JOIN certificates c ON c.registration_id = r.id
        WHERE r.event_id = ? AND r.attended = 1 AND c.id IS NULL
        """,
        (event_id,),
    ).fetchall()

    if not eligible:
        flash("No new certificates to generate (either no one attended or all are already issued).", "error")
        return redirect(url_for("admin.view_registrations", event_id=event_id))

    cert_dir = Path(current_app.config["CERTIFICATES_DIR"])
    college_name = current_app.config["COLLEGE_NAME"]
    today_str = date.today().isoformat()

    created = 0
    for row in eligible:
        cert_code = generate_cert_code(event["date"])
        # Ensure uniqueness even in the rare event of a collision
        while db.execute(
            "SELECT id FROM certificates WHERE cert_code = ?", (cert_code,)
        ).fetchone():
            cert_code = generate_cert_code(event["date"])

        pdf_path = cert_dir / f"{cert_code}.pdf"
        build_certificate_pdf(
            output_path=pdf_path,
            college_name=college_name,
            student_name=row["student_name"],
            event_title=event["title"],
            event_date=event["date"],
            cert_code=cert_code,
            verify_url=build_verify_url(cert_code),
        )

        db.execute(
            """
            INSERT INTO certificates (cert_code, registration_id, issued_on)
            VALUES (?, ?, ?)
            """,
            (cert_code, row["registration_id"], today_str),
        )
        created += 1

    db.commit()
    flash(f"Generated {created} certificate(s) successfully.", "success")
    return redirect(url_for("admin.view_registrations", event_id=event_id))


@bp.route("/certificates/<cert_code>/download")
@login_required
def download(cert_code):
    """Download a certificate PDF (only for the owning student or an admin)."""
    db = get_db()
    cert = db.execute(
        """
        SELECT c.cert_code, r.user_id, r.attended,
               u.name AS student_name,
               e.title AS event_title, e.date AS event_date
        FROM certificates c
        JOIN registrations r ON r.id = c.registration_id
        JOIN users u ON u.id = r.user_id
        JOIN events e ON e.id = r.event_id
        WHERE c.cert_code = ?
        """,
        (cert_code,),
    ).fetchone()

    if cert is None:
        abort(404)

    if g.user["role"] != "admin" and cert["user_id"] != g.user["id"]:
        abort(403)

    if cert["attended"] != 1:
        flash("Certificate is only available for students marked present.", "error")
        return redirect(url_for("events.my_events"))

    pdf_path = Path(current_app.config["CERTIFICATES_DIR"]) / f"{cert['cert_code']}.pdf"
    if not pdf_path.exists():
        build_certificate_pdf(
            output_path=pdf_path,
            college_name=current_app.config["COLLEGE_NAME"],
            student_name=cert["student_name"],
            event_title=cert["event_title"],
            event_date=cert["event_date"],
            cert_code=cert["cert_code"],
            verify_url=build_verify_url(cert["cert_code"]),
        )

    return send_file(
        pdf_path,
        as_attachment=True,
        download_name=f"{cert['cert_code']}.pdf",
        mimetype="application/pdf",
    )


@bp.route("/verify", methods=("GET",))
def verify():
    """Public page to verify a certificate by its unique ID."""
    code = request.args.get("code", "").strip().upper()
    searched = "code" in request.args
    certificate = None

    if searched and code:
        db = get_db()
        certificate = db.execute(
            """
            SELECT c.cert_code, c.issued_on,
                   u.name AS student_name, u.roll_no,
                   e.title AS event_title, e.date AS event_date, e.venue
            FROM certificates c
            JOIN registrations r ON r.id = c.registration_id
            JOIN users u ON u.id = r.user_id
            JOIN events e ON e.id = r.event_id
            WHERE c.cert_code = ? AND r.attended = 1
            """,
            (code,),
        ).fetchone()

    return render_template(
        "certificates/verify.html",
        code=code,
        searched=searched,
        certificate=certificate,
    )
