"""
KrishiScan - System 2: Back End of Profile Page (REST API)
Flask + SQLite.  Run:  python app.py   ->  http://127.0.0.1:5000

Endpoints (resource = "profiles")
  POST   /api/profiles        Create
  GET    /api/profiles        Read (list, optional ?q=search)
  GET    /api/profiles/<id>   Read (one)
  PUT    /api/profiles/<id>   Update
  DELETE /api/profiles/<id>   Delete
  GET    /api/health          Health check (used by the hosting service)

Environment variables (all optional)
  KRISHI_DB    path of the SQLite file   (default: backend/krishiscan.db)
  SEED_DEMO    set to 1 to insert sample farmers when the table is empty
  PORT         port for `python app.py`  (default: 5000)
"""
import os
import re
import sqlite3
from datetime import datetime, timezone

from flask import Flask, g, jsonify, request, send_from_directory

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("KRISHI_DB", os.path.join(BASE, "krishiscan.db"))
FRONTEND = os.path.join(BASE, "..", "frontend")

app = Flask(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name   TEXT NOT NULL,
    phone       TEXT NOT NULL UNIQUE,
    email       TEXT,
    district    TEXT NOT NULL,
    upazila     TEXT,
    village     TEXT,
    crops       TEXT,
    farm_size   REAL,
    language    TEXT NOT NULL DEFAULT 'bn',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
"""

FIELDS = ["full_name", "phone", "email", "district", "upazila",
          "village", "crops", "farm_size", "language"]


# ---------- database helpers ----------
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(SCHEMA)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------- validation ----------
PHONE_RE = re.compile(r"^(?:\+?88)?01[3-9]\d{8}$")  # Bangladesh mobile
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate(data, partial=False):
    """Return (clean_dict, errors_dict)."""
    errors, clean = {}, {}
    for f in FIELDS:
        if f in data:
            v = data[f]
            clean[f] = v.strip() if isinstance(v, str) else v

    def need(f):
        return not partial or f in clean

    if need("full_name") and not clean.get("full_name"):
        errors["full_name"] = "Full name is required."
    if need("phone"):
        p = (clean.get("phone") or "").replace(" ", "").replace("-", "")
        if not PHONE_RE.match(p):
            errors["phone"] = "Enter a valid Bangladeshi mobile number (e.g. 01712345678)."
        else:
            clean["phone"] = p
    if need("district") and not clean.get("district"):
        errors["district"] = "District is required."
    if clean.get("email") and not EMAIL_RE.match(clean["email"]):
        errors["email"] = "Enter a valid email address."
    if "language" in clean and clean["language"] not in ("bn", "en"):
        errors["language"] = "Language must be 'bn' or 'en'."
    if clean.get("farm_size") not in (None, ""):
        try:
            clean["farm_size"] = float(clean["farm_size"])
            if clean["farm_size"] < 0:
                raise ValueError
        except (TypeError, ValueError):
            errors["farm_size"] = "Farm size must be a positive number (acres)."
    elif "farm_size" in clean:
        clean["farm_size"] = None
    clean.setdefault("language", "bn") if not partial else None
    return clean, errors


def row(r):
    return dict(r) if r else None


def err(status, message, details=None):
    body = {"error": message}
    if details:
        body["details"] = details
    return jsonify(body), status


# ---------- CORS (lets the front end run on a different port) ----------
@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS"
    return resp


@app.route("/api/<path:_any>", methods=["OPTIONS"])
def preflight(_any):
    return "", 204


# ---------- CRUD ----------
@app.post("/api/profiles")                       # CREATE
def create_profile():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err(400, "Request body must be JSON.")
    clean, errors = validate(data)
    if errors:
        return err(422, "Validation failed.", errors)
    ts = now()
    try:
        cur = db().execute(
            "INSERT INTO profiles (full_name, phone, email, district, upazila, village,"
            " crops, farm_size, language, created_at, updated_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (clean["full_name"], clean["phone"], clean.get("email"), clean["district"],
             clean.get("upazila"), clean.get("village"), clean.get("crops"),
             clean.get("farm_size"), clean["language"], ts, ts))
        db().commit()
    except sqlite3.IntegrityError:
        return err(409, "A profile with this phone number already exists.",
                   {"phone": "Already registered."})
    r = db().execute("SELECT * FROM profiles WHERE id=?", (cur.lastrowid,)).fetchone()
    resp = jsonify(row(r))
    resp.status_code = 201
    resp.headers["Location"] = f"/api/profiles/{cur.lastrowid}"
    return resp


@app.get("/api/profiles")                        # READ (list)
def list_profiles():
    q = (request.args.get("q") or "").strip()
    if q:
        like = f"%{q}%"
        rows = db().execute(
            "SELECT * FROM profiles WHERE full_name LIKE ? OR phone LIKE ?"
            " OR district LIKE ? OR crops LIKE ? ORDER BY id DESC",
            (like, like, like, like)).fetchall()
    else:
        rows = db().execute("SELECT * FROM profiles ORDER BY id DESC").fetchall()
    return jsonify([row(r) for r in rows])


@app.get("/api/profiles/<int:pid>")              # READ (one)
def get_profile(pid):
    r = db().execute("SELECT * FROM profiles WHERE id=?", (pid,)).fetchone()
    return jsonify(row(r)) if r else err(404, "Profile not found.")


@app.put("/api/profiles/<int:pid>")              # UPDATE
def update_profile(pid):
    existing = db().execute("SELECT * FROM profiles WHERE id=?", (pid,)).fetchone()
    if not existing:
        return err(404, "Profile not found.")
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err(400, "Request body must be JSON.")
    merged = {**{f: existing[f] for f in FIELDS}, **data}
    clean, errors = validate(merged)
    if errors:
        return err(422, "Validation failed.", errors)
    try:
        db().execute(
            "UPDATE profiles SET full_name=?, phone=?, email=?, district=?, upazila=?,"
            " village=?, crops=?, farm_size=?, language=?, updated_at=? WHERE id=?",
            (clean["full_name"], clean["phone"], clean.get("email"), clean["district"],
             clean.get("upazila"), clean.get("village"), clean.get("crops"),
             clean.get("farm_size"), clean["language"], now(), pid))
        db().commit()
    except sqlite3.IntegrityError:
        return err(409, "A profile with this phone number already exists.",
                   {"phone": "Already registered."})
    r = db().execute("SELECT * FROM profiles WHERE id=?", (pid,)).fetchone()
    return jsonify(row(r))


@app.delete("/api/profiles/<int:pid>")           # DELETE
def delete_profile(pid):
    cur = db().execute("DELETE FROM profiles WHERE id=?", (pid,))
    db().commit()
    if cur.rowcount == 0:
        return err(404, "Profile not found.")
    return "", 204


@app.errorhandler(404)
def not_found(_e):
    return err(404, "Not found.")


@app.get("/api/health")                          # used by the live host
def health():
    return jsonify({"status": "ok", "service": "krishiscan-profile-api"})


@app.errorhandler(405)
def method_not_allowed(_e):
    return err(405, "Method not allowed.")


# ---------- optional demo data ----------
DEMO_PROFILES = [
    ("Abdul Karim",   "01712345678", "abdul.karim@example.com", "Mymensingh", "Trishal",  "Dhala",     "Rice, Potato",  2.5, "bn"),
    ("Rahima Begum",  "01811223344", None,                      "Gazipur",    "Kaliakair","Mouchak",   "Tomato",        1.2, "bn"),
    ("Shafiqul Islam","01911556677", "shafiq@example.com",      "Rajshahi",   "Paba",     "Horian",    "Rice, Jute",    4.0, "en"),
    ("Nasima Akter",  "01511889900", None,                      "Bogura",     "Sherpur",  "Chandanbaisha", "Potato",    0.8, "bn"),
]


def seed_demo():
    with sqlite3.connect(DB_PATH) as conn:
        if conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]:
            return
        ts = now()
        conn.executemany(
            "INSERT INTO profiles (full_name, phone, email, district, upazila, village,"
            " crops, farm_size, language, created_at, updated_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [p + (ts, ts) for p in DEMO_PROFILES])


# ---------- serve the front end too (so one command runs everything) ----------
@app.get("/")
def index():
    return send_from_directory(FRONTEND, "index.html")


init_db()
if os.environ.get("SEED_DEMO") == "1":
    seed_demo()
import os
from flask import send_from_directory

@app.route("/scan.html")
def scan_page():
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend")
    return send_from_directory(folder, "scan.html")
@app.route("/login.html")
def login_page():
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend")
    return send_from_directory(folder, "login.html")

if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", 5000)))
