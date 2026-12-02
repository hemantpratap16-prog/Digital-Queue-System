import os
import sqlite3
from datetime import datetime, date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "queue.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-development-secret-key")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token_number TEXT NOT NULL UNIQUE,
            student_name TEXT NOT NULL,
            service_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'Waiting'
                CHECK(status IN ('Waiting','In Progress','Completed','Cancelled')),
            created_at TEXT NOT NULL,
            FOREIGN KEY(service_id) REFERENCES services(id)
        );
        """)
        for service in ["Administrative Office", "Fee Counter", "Library", "Examination Cell"]:
            db.execute("INSERT OR IGNORE INTO services(name) VALUES (?)", (service,))
        admin_username = os.environ.get("ADMIN_USERNAME", "admin")
        admin_password = os.environ.get("ADMIN_PASSWORD", "Queue@123")
        admin = db.execute("SELECT id FROM admins WHERE username = ?", (admin_username,)).fetchone()
        if not admin:
            db.execute(
                "INSERT INTO admins(username, password_hash) VALUES (?, ?)",
                (admin_username, generate_password_hash(admin_password))
            )


def next_token_number(db):
    prefix = date.today().strftime("%y%m%d")
    row = db.execute(
        "SELECT COUNT(*) AS total FROM tokens WHERE token_number LIKE ?",
        (f"Q{prefix}-%",)
    ).fetchone()
    return f"Q{prefix}-{row['total'] + 1:03d}"


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Please log in as administrator.", "warning")
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper


@app.route("/")
def index():
    with get_db() as db:
        services = db.execute("SELECT * FROM services ORDER BY name").fetchall()
    return render_template("index.html", services=services)


@app.post("/generate")
def generate_token():
    student_name = request.form.get("student_name", "").strip()
    service_id = request.form.get("service_id", "").strip()

    if not student_name or len(student_name) > 60:
        flash("Please enter a name (maximum 60 characters).", "danger")
        return redirect(url_for("index"))

    with get_db() as db:
        service = db.execute("SELECT * FROM services WHERE id = ?", (service_id,)).fetchone()
        if not service:
            flash("Please select a valid service.", "danger")
            return redirect(url_for("index"))
        token_number = next_token_number(db)
        db.execute(
            """INSERT INTO tokens(token_number, student_name, service_id, status, created_at)
               VALUES (?, ?, ?, 'Waiting', ?)""",
            (token_number, student_name, service_id, datetime.now().isoformat(timespec="seconds"))
        )
    return redirect(url_for("track_token", token_number=token_number))


@app.route("/track", methods=["GET", "POST"])
def track():
    if request.method == "POST":
        token_number = request.form.get("token_number", "").strip().upper()
        return redirect(url_for("track_token", token_number=token_number))
    return render_template("track.html")


@app.route("/track/<token_number>")
def track_token(token_number):
    with get_db() as db:
        token = db.execute("""
            SELECT t.*, s.name AS service_name
            FROM tokens t JOIN services s ON s.id = t.service_id
            WHERE t.token_number = ?
        """, (token_number.upper(),)).fetchone()
        position = None
        if token and token["status"] in ("Waiting", "In Progress"):
            ahead = db.execute("""
                SELECT COUNT(*) AS total FROM tokens
                WHERE service_id = ? AND date(created_at) = date(?)
                  AND id < ? AND status = 'Waiting'
            """, (token["service_id"], token["created_at"], token["id"])).fetchone()
            position = ahead["total"] + (1 if token["status"] == "Waiting" else 0)
    return render_template("token.html", token=token, position=position)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with get_db() as db:
            admin = db.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
        if admin and check_password_hash(admin["password_hash"], password):
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            return redirect(url_for("admin_dashboard"))
        flash("Incorrect username or password.", "danger")
    return render_template("admin_login.html")


@app.route("/admin")
@admin_required
def admin_dashboard():
    with get_db() as db:
        tokens = db.execute("""
            SELECT t.*, s.name AS service_name
            FROM tokens t JOIN services s ON s.id = t.service_id
            WHERE date(t.created_at) = date('now', 'localtime')
            ORDER BY CASE t.status
                WHEN 'In Progress' THEN 0 WHEN 'Waiting' THEN 1
                ELSE 2 END, t.id
        """).fetchall()
        counts = {
            "waiting": db.execute("SELECT COUNT(*) FROM tokens WHERE status='Waiting' AND date(created_at)=date('now','localtime')").fetchone()[0],
            "progress": db.execute("SELECT COUNT(*) FROM tokens WHERE status='In Progress' AND date(created_at)=date('now','localtime')").fetchone()[0],
            "completed": db.execute("SELECT COUNT(*) FROM tokens WHERE status='Completed' AND date(created_at)=date('now','localtime')").fetchone()[0],
        }
    return render_template("admin.html", tokens=tokens, counts=counts)


@app.post("/admin/next")
@admin_required
def call_next():
    service_id = request.form.get("service_id", "")
    with get_db() as db:
        if service_id == "all":
            current = db.execute("SELECT id FROM tokens WHERE status='In Progress' AND date(created_at)=date('now','localtime')").fetchone()
            if current:
                db.execute("UPDATE tokens SET status='Completed' WHERE id=?", (current["id"],))
            nxt = db.execute("""
                SELECT id FROM tokens WHERE status='Waiting'
                AND date(created_at)=date('now','localtime') ORDER BY id LIMIT 1
            """).fetchone()
        else:
            current = db.execute("""SELECT id FROM tokens WHERE status='In Progress'
                AND service_id=? AND date(created_at)=date('now','localtime')""", (service_id,)).fetchone()
            if current:
                db.execute("UPDATE tokens SET status='Completed' WHERE id=?", (current["id"],))
            nxt = db.execute("""SELECT id FROM tokens WHERE status='Waiting'
                AND service_id=? AND date(created_at)=date('now','localtime')
                ORDER BY id LIMIT 1""", (service_id,)).fetchone()
        if nxt:
            db.execute("UPDATE tokens SET status='In Progress' WHERE id=?", (nxt["id"],))
            flash("Next token has been called.", "success")
        else:
            flash("There are no waiting tokens for that selection.", "warning")
    return redirect(url_for("admin_dashboard"))


@app.post("/admin/status/<int:token_id>")
@admin_required
def update_status(token_id):
    new_status = request.form.get("status")
    if new_status not in ("Completed", "Cancelled", "Waiting"):
        flash("Invalid status update.", "danger")
    else:
        with get_db() as db:
            db.execute("UPDATE tokens SET status=? WHERE id=?", (new_status, token_id))
        flash("Token status updated.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
