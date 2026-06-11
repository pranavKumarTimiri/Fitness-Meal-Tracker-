"""
FitTrack - Fitness & Meal Tracker Backend
Flask + SQLite REST API with JWT Authentication
"""

import sqlite3
import os
import jwt
import bcrypt
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, request, jsonify, g
from flask_cors import CORS

app = Flask(__name__)
CORS(app, origins=["http://localhost:3000"], supports_credentials=True)

# ─── Config ───────────────────────────────────────────────────────────────────
SECRET_KEY = os.environ.get("JWT_SECRET", "fitness_tracker_secret_key_2024")
DB_PATH = os.path.join(os.path.dirname(__file__), "fitness.db")


# ─── Database ─────────────────────────────────────────────────────────────────
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(e=None):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS Users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT    NOT NULL,
            email         TEXT    NOT NULL UNIQUE,
            password_hash TEXT    NOT NULL,
            created_at    TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS Meals (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            name       TEXT    NOT NULL,
            calories   INTEGER NOT NULL,
            date       TEXT    NOT NULL,
            created_at TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS Workouts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL,
            type            TEXT    NOT NULL,
            duration        INTEGER NOT NULL,
            calories_burned INTEGER NOT NULL,
            date            TEXT    NOT NULL,
            created_at      TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE
        );
    """)
    conn.commit()
    conn.close()
    print(f"✅ Database ready: {DB_PATH}")


# ─── Auth Helpers ─────────────────────────────────────────────────────────────
def generate_token(user_id, email, name):
    payload = {
        "id": user_id,
        "email": email,
        "name": name,
        "exp": datetime.utcnow() + timedelta(days=7),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


def auth_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"error": "Access token required"}), 401
        token = auth.split(" ", 1)[1]
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            g.current_user = payload
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 403
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 403
        return f(*args, **kwargs)
    return decorated


def row_to_dict(row):
    return dict(row) if row else None


# ─── Auth Routes ──────────────────────────────────────────────────────────────
@app.post("/api/auth/register")
def register():
    data = request.get_json()
    name = (data or {}).get("name", "").strip()
    email = (data or {}).get("email", "").strip().lower()
    password = (data or {}).get("password", "")

    if not name or not email or not password:
        return jsonify({"error": "Name, email, and password are required"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    db = get_db()
    existing = db.execute("SELECT id FROM Users WHERE email = ?", (email,)).fetchone()
    if existing:
        return jsonify({"error": "Email already registered"}), 409

    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    cur = db.execute(
        "INSERT INTO Users (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email, pw_hash),
    )
    db.commit()

    user = {"id": cur.lastrowid, "name": name, "email": email}
    token = generate_token(user["id"], email, name)
    return jsonify({"message": "Account created successfully", "token": token, "user": user}), 201


@app.post("/api/auth/login")
def login():
    data = request.get_json()
    email = (data or {}).get("email", "").strip().lower()
    password = (data or {}).get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    db = get_db()
    user = db.execute("SELECT * FROM Users WHERE email = ?", (email,)).fetchone()
    if not user:
        return jsonify({"error": "Invalid email or password"}), 401

    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return jsonify({"error": "Invalid email or password"}), 401

    token = generate_token(user["id"], user["email"], user["name"])
    return jsonify({
        "message": "Login successful",
        "token": token,
        "user": {"id": user["id"], "name": user["name"], "email": user["email"]},
    })


# ─── Meals Routes ─────────────────────────────────────────────────────────────
@app.get("/api/meals")
@auth_required
def get_meals():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM Meals WHERE user_id = ? ORDER BY date DESC, created_at DESC",
        (g.current_user["id"],),
    ).fetchall()
    return jsonify([row_to_dict(r) for r in rows])


@app.get("/api/meals/<int:meal_id>")
@auth_required
def get_meal(meal_id):
    db = get_db()
    row = db.execute(
        "SELECT * FROM Meals WHERE id = ? AND user_id = ?",
        (meal_id, g.current_user["id"]),
    ).fetchone()
    if not row:
        return jsonify({"error": "Meal not found"}), 404
    return jsonify(row_to_dict(row))


@app.post("/api/meals")
@auth_required
def create_meal():
    data = request.get_json()
    name = (data or {}).get("name", "").strip()
    calories = (data or {}).get("calories")
    date = (data or {}).get("date", "").strip()

    if not name or calories is None or not date:
        return jsonify({"error": "Name, calories, and date are required"}), 400
    try:
        calories = int(calories)
        if calories < 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "Calories must be a non-negative integer"}), 400

    db = get_db()
    cur = db.execute(
        "INSERT INTO Meals (user_id, name, calories, date) VALUES (?, ?, ?, ?)",
        (g.current_user["id"], name, calories, date),
    )
    db.commit()
    meal = db.execute("SELECT * FROM Meals WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(row_to_dict(meal)), 201


@app.put("/api/meals/<int:meal_id>")
@auth_required
def update_meal(meal_id):
    db = get_db()
    existing = db.execute(
        "SELECT * FROM Meals WHERE id = ? AND user_id = ?",
        (meal_id, g.current_user["id"]),
    ).fetchone()
    if not existing:
        return jsonify({"error": "Meal not found"}), 404

    data = request.get_json() or {}
    name = data.get("name", existing["name"])
    calories = data.get("calories", existing["calories"])
    date = data.get("date", existing["date"])

    db.execute(
        "UPDATE Meals SET name = ?, calories = ?, date = ? WHERE id = ? AND user_id = ?",
        (name, calories, date, meal_id, g.current_user["id"]),
    )
    db.commit()
    updated = db.execute("SELECT * FROM Meals WHERE id = ?", (meal_id,)).fetchone()
    return jsonify(row_to_dict(updated))


@app.delete("/api/meals/<int:meal_id>")
@auth_required
def delete_meal(meal_id):
    db = get_db()
    cur = db.execute(
        "DELETE FROM Meals WHERE id = ? AND user_id = ?",
        (meal_id, g.current_user["id"]),
    )
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "Meal not found"}), 404
    return jsonify({"message": "Meal deleted successfully"})


# ─── Workouts Routes ──────────────────────────────────────────────────────────
@app.get("/api/workouts")
@auth_required
def get_workouts():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM Workouts WHERE user_id = ? ORDER BY date DESC, created_at DESC",
        (g.current_user["id"],),
    ).fetchall()
    return jsonify([row_to_dict(r) for r in rows])


@app.get("/api/workouts/<int:workout_id>")
@auth_required
def get_workout(workout_id):
    db = get_db()
    row = db.execute(
        "SELECT * FROM Workouts WHERE id = ? AND user_id = ?",
        (workout_id, g.current_user["id"]),
    ).fetchone()
    if not row:
        return jsonify({"error": "Workout not found"}), 404
    return jsonify(row_to_dict(row))


@app.post("/api/workouts")
@auth_required
def create_workout():
    data = request.get_json()
    w_type = (data or {}).get("type", "").strip()
    duration = (data or {}).get("duration")
    calories_burned = (data or {}).get("calories_burned")
    date = (data or {}).get("date", "").strip()

    if not w_type or duration is None or calories_burned is None or not date:
        return jsonify({"error": "Type, duration, calories_burned, and date are required"}), 400
    try:
        duration = int(duration)
        calories_burned = int(calories_burned)
        if duration <= 0 or calories_burned < 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "Duration must be positive; calories_burned must be non-negative"}), 400

    db = get_db()
    cur = db.execute(
        "INSERT INTO Workouts (user_id, type, duration, calories_burned, date) VALUES (?, ?, ?, ?, ?)",
        (g.current_user["id"], w_type, duration, calories_burned, date),
    )
    db.commit()
    workout = db.execute("SELECT * FROM Workouts WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(row_to_dict(workout)), 201


@app.put("/api/workouts/<int:workout_id>")
@auth_required
def update_workout(workout_id):
    db = get_db()
    existing = db.execute(
        "SELECT * FROM Workouts WHERE id = ? AND user_id = ?",
        (workout_id, g.current_user["id"]),
    ).fetchone()
    if not existing:
        return jsonify({"error": "Workout not found"}), 404

    data = request.get_json() or {}
    w_type = data.get("type", existing["type"])
    duration = data.get("duration", existing["duration"])
    calories_burned = data.get("calories_burned", existing["calories_burned"])
    date = data.get("date", existing["date"])

    db.execute(
        "UPDATE Workouts SET type=?, duration=?, calories_burned=?, date=? WHERE id=? AND user_id=?",
        (w_type, duration, calories_burned, date, workout_id, g.current_user["id"]),
    )
    db.commit()
    updated = db.execute("SELECT * FROM Workouts WHERE id = ?", (workout_id,)).fetchone()
    return jsonify(row_to_dict(updated))


@app.delete("/api/workouts/<int:workout_id>")
@auth_required
def delete_workout(workout_id):
    db = get_db()
    cur = db.execute(
        "DELETE FROM Workouts WHERE id = ? AND user_id = ?",
        (workout_id, g.current_user["id"]),
    )
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "Workout not found"}), 404
    return jsonify({"message": "Workout deleted successfully"})


# ─── Summary Routes ───────────────────────────────────────────────────────────
@app.get("/api/summary/daily")
@auth_required
def daily_summary():
    date = request.args.get("date", datetime.now().strftime("%Y-%m-%d"))
    uid = g.current_user["id"]
    db = get_db()

    meals = db.execute(
        "SELECT * FROM Meals WHERE user_id=? AND date=? ORDER BY created_at ASC",
        (uid, date),
    ).fetchall()
    workouts = db.execute(
        "SELECT * FROM Workouts WHERE user_id=? AND date=? ORDER BY created_at ASC",
        (uid, date),
    ).fetchall()

    total_consumed = sum(m["calories"] for m in meals)
    total_burned = sum(w["calories_burned"] for w in workouts)
    total_minutes = sum(w["duration"] for w in workouts)

    return jsonify({
        "date": date,
        "summary": {
            "total_calories_consumed": total_consumed,
            "total_calories_burned": total_burned,
            "net_calories": total_consumed - total_burned,
            "total_workout_minutes": total_minutes,
            "meal_count": len(meals),
            "workout_count": len(workouts),
        },
        "meals": [row_to_dict(m) for m in meals],
        "workouts": [row_to_dict(w) for w in workouts],
    })


@app.get("/api/summary/weekly")
@auth_required
def weekly_summary():
    uid = g.current_user["id"]
    db = get_db()

    week = []
    for i in range(6, -1, -1):
        d = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        meals = db.execute(
            "SELECT SUM(calories) as total FROM Meals WHERE user_id=? AND date=?",
            (uid, d),
        ).fetchone()
        workouts = db.execute(
            "SELECT SUM(calories_burned) as total, SUM(duration) as duration FROM Workouts WHERE user_id=? AND date=?",
            (uid, d),
        ).fetchone()
        week.append({
            "date": d,
            "calories_consumed": meals["total"] or 0,
            "calories_burned": workouts["total"] or 0,
            "workout_minutes": workouts["duration"] or 0,
        })

    return jsonify({"week": week})


# ─── Health Check ─────────────────────────────────────────────────────────────
@app.get("/api/health")
def health():
    return jsonify({"status": "OK", "message": "FitTrack API is running"})


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": f"Route {request.method} {request.path} not found"}), 404


# ─── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    print("\n🚀 FitTrack API running on http://localhost:5000")
    print("📊 Health check: http://localhost:5000/api/health\n")
    app.run(host="0.0.0.0", port=5000, debug=True)
