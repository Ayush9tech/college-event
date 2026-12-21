from datetime import date
from pathlib import Path
from flask import Flask, render_template
from config import Config
import db as database
from routes import admin, auth, certificates, events


def create_app(test_config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    # Ensure certificates folder exists
    Path(app.config["CERTIFICATES_DIR"]).mkdir(parents=True, exist_ok=True)

    # Set up database helpers and create tables
    database.init_app(app)
    with app.app_context():
        database.init_db()

    # Register blueprints
    app.register_blueprint(auth.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(events.bp)
    app.register_blueprint(certificates.bp)

    @app.route("/")
    def home():
        db = database.get_db()
        today_str = date.today().isoformat()

        upcoming_events = db.execute(
            """
            SELECT e.*, COUNT(r.id) AS registered_count
            FROM events e
            LEFT JOIN registrations r ON r.event_id = e.id
            WHERE e.date >= ?
            GROUP BY e.id
            ORDER BY e.date ASC
            LIMIT 3
            """,
            (today_str,),
        ).fetchall()

        stats = {
            "events": db.execute("SELECT COUNT(*) AS c FROM events").fetchone()["c"],
            "students": db.execute(
                "SELECT COUNT(*) AS c FROM users WHERE role = 'student'"
            ).fetchone()["c"],
            "certificates": db.execute(
                "SELECT COUNT(*) AS c FROM certificates"
            ).fetchone()["c"],
        }

        return render_template(
            "index.html",
            upcoming_events=upcoming_events,
            stats=stats,
            today=today_str,
        )

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("errors/500.html"), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
