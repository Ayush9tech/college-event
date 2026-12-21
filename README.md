# College Event Registration and Certificate Generator

A simple Flask + SQLite web app for UPTTI Kanpur to manage college events, student registrations, attendance, PDF certificates with QR codes, and public certificate verification.

## Features
- Student and admin authentication with hashed passwords (`werkzeug.security`)
- Admin event management (create, edit, delete)
- Student event browsing, registration (with duplicate, seat-limit, and deadline checks), and My Events page
- Admin attendance tracking (present/absent) per event registration
- PDF certificate generation (`reportlab` + `qrcode`) for attended students only
- Public `/verify` page for checking certificate IDs (also linked by QR code)

## Project Structure
- `app.py` - Flask app factory and blueprint registration
- `config.py` - reads settings from `.env`
- `db.py` - SQLite schema and connection helpers
- `certificate_utils.py` - certificate ID, QR code, and PDF generation
- `routes/` - `auth.py`, `admin.py`, `events.py`, `certificates.py`
- `templates/` - Jinja HTML templates
- `static/style.css` - basic styling
- `certificates/` - generated PDF files (ignored by git)
- `seed.py` - inserts sample users, events, and registrations
- `tests/` - pytest suite covering normal, invalid, and boundary cases

## Setup and Run
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set a random SECRET_KEY
python seed.py
python app.py
```

Open `http://127.0.0.1:5000/`.

Sample accounts from `seed.py`:
- Admin: `admin@uptti.edu` / `admin123`
- Student: `aarav@uptti.edu` / `student123`

## Run Tests
```bash
.venv/bin/pytest -v
```
