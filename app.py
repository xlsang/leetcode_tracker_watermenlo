import sqlite3
from datetime import date, timedelta
from pathlib import Path

from flask import Flask, g, jsonify, render_template, request

# Edit this list to add/remove practice categories - no schema change needed.
CATEGORIES = ["SQL", "Python", "C#"]

DAILY_GOAL = 3

RING_RADIUS = 95
RING_CIRCUMFERENCE = 2 * 3.141592653589793 * RING_RADIUS


def ring_offset(total, goal):
    progress = min(total / goal, 1) if goal else 0
    return round(RING_CIRCUMFERENCE * (1 - progress), 1)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "leetcode.db"

app = Flask(__name__)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS practice_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            logged_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


def today_counts(db):
    rows = db.execute(
        """
        SELECT category, COUNT(*) AS cnt
        FROM practice_log
        WHERE date(logged_at, 'localtime') = date('now', 'localtime')
        GROUP BY category
        """
    ).fetchall()
    counts = {c: 0 for c in CATEGORIES}
    for row in rows:
        counts[row["category"]] = row["cnt"]
    return counts


def day_totals_map(db):
    rows = db.execute(
        """
        SELECT date(logged_at, 'localtime') AS day, COUNT(*) AS cnt
        FROM practice_log
        GROUP BY day
        """
    ).fetchall()
    return {row["day"]: row["cnt"] for row in rows}


def current_streak(day_totals):
    streak = 0
    cursor_day = date.today()
    # If today hasn't hit the goal yet, streak counts consecutive prior days
    # (today doesn't break an in-progress streak until the day is over).
    if day_totals.get(cursor_day.isoformat(), 0) < DAILY_GOAL:
        cursor_day -= timedelta(days=1)

    while day_totals.get(cursor_day.isoformat(), 0) >= DAILY_GOAL:
        streak += 1
        cursor_day -= timedelta(days=1)

    return streak


def best_streak(day_totals):
    qualifying_days = sorted(
        date.fromisoformat(day) for day, cnt in day_totals.items() if cnt >= DAILY_GOAL
    )
    if not qualifying_days:
        return 0

    best = run = 1
    for prev_day, this_day in zip(qualifying_days, qualifying_days[1:]):
        if (this_day - prev_day).days == 1:
            run += 1
            best = max(best, run)
        else:
            run = 1
    return best


def recent_day_status(day_totals, n=5):
    today = date.today()
    days = [today - timedelta(days=i) for i in range(n - 1, -1, -1)]
    return [day_totals.get(d.isoformat(), 0) >= DAILY_GOAL for d in days]


def all_time_counts(db):
    rows = db.execute(
        "SELECT category, COUNT(*) AS cnt FROM practice_log GROUP BY category"
    ).fetchall()
    counts = {c: 0 for c in CATEGORIES}
    for row in rows:
        counts[row["category"]] = row["cnt"]
    return counts


@app.route("/")
def index():
    db = get_db()
    counts = today_counts(db)
    total = sum(counts.values())
    day_totals = day_totals_map(db)
    all_time = all_time_counts(db)
    return render_template(
        "index.html",
        categories=CATEGORIES,
        counts=counts,
        total=total,
        goal=DAILY_GOAL,
        goal_met=total >= DAILY_GOAL,
        streak=current_streak(day_totals),
        recent_days=recent_day_status(day_totals),
        all_time=all_time,
        ring_circumference=RING_CIRCUMFERENCE,
        ring_offset=ring_offset(total, DAILY_GOAL),
    )


@app.route("/log", methods=["POST"])
def log_practice():
    data = request.get_json(silent=True) or {}
    category = data.get("category")
    if category not in CATEGORIES:
        return jsonify({"error": "unknown category"}), 400

    db = get_db()
    db.execute("INSERT INTO practice_log (category) VALUES (?)", (category,))
    db.commit()

    counts = today_counts(db)
    total = sum(counts.values())
    day_totals = day_totals_map(db)
    all_time = all_time_counts(db)
    return jsonify(
        {
            "counts": counts,
            "total": total,
            "goal": DAILY_GOAL,
            "goal_met": total >= DAILY_GOAL,
            "streak": current_streak(day_totals),
            "recent_days": recent_day_status(day_totals),
            "all_time": all_time,
            "all_time_total": sum(all_time.values()),
            "ring_offset": ring_offset(total, DAILY_GOAL),
            "ring_circumference": RING_CIRCUMFERENCE,
        }
    )


@app.route("/dashboard")
def dashboard():
    db = get_db()
    counts = today_counts(db)
    total = sum(counts.values())
    day_totals = day_totals_map(db)
    all_time = all_time_counts(db)
    return render_template(
        "dashboard.html",
        categories=CATEGORIES,
        goal=DAILY_GOAL,
        total=total,
        goal_met=total >= DAILY_GOAL,
        streak=current_streak(day_totals),
        best_streak=best_streak(day_totals),
        all_time=all_time,
        all_time_total=sum(all_time.values()),
    )


def bucket_query(bucket_expr, since_expr, limit):
    """Run a GROUP BY rollup keyed by a date-bucket expression, category-pivoted."""
    db = get_db()
    rows = db.execute(
        f"""
        SELECT {bucket_expr} AS bucket, category, COUNT(*) AS cnt
        FROM practice_log
        WHERE logged_at >= {since_expr}
        GROUP BY bucket, category
        ORDER BY bucket
        """
    ).fetchall()

    buckets = {}
    for row in rows:
        buckets.setdefault(row["bucket"], {c: 0 for c in CATEGORIES})[row["category"]] = row["cnt"]

    ordered_labels = sorted(buckets.keys())[-limit:]
    series = {c: [buckets.get(label, {}).get(c, 0) for label in ordered_labels] for c in CATEGORIES}
    totals = [sum(buckets.get(label, {}).values()) for label in ordered_labels]
    return {"labels": ordered_labels, "series": series, "totals": totals}


@app.route("/api/summary")
def api_summary():
    range_ = request.args.get("range", "daily")

    if range_ == "daily":
        data = bucket_query(
            "date(logged_at, 'localtime')", "date('now', 'localtime', '-30 days')", 30
        )
    elif range_ == "weekly":
        data = bucket_query(
            "strftime('%Y-W%W', logged_at, 'localtime')",
            "date('now', 'localtime', '-84 days')",
            12,
        )
    elif range_ == "monthly":
        data = bucket_query(
            "strftime('%Y-%m', logged_at, 'localtime')",
            "date('now', 'localtime', '-12 months')",
            12,
        )
    elif range_ == "quarterly":
        db = get_db()
        rows = db.execute(
            """
            SELECT strftime('%Y', logged_at, 'localtime') AS yr,
                   ((CAST(strftime('%m', logged_at, 'localtime') AS INTEGER) - 1) / 3) + 1 AS q,
                   category, COUNT(*) AS cnt
            FROM practice_log
            WHERE logged_at >= date('now', 'localtime', '-24 months')
            GROUP BY yr, q, category
            ORDER BY yr, q
            """
        ).fetchall()
        buckets = {}
        for row in rows:
            label = f"{row['yr']}-Q{row['q']}"
            buckets.setdefault(label, {c: 0 for c in CATEGORIES})[row["category"]] = row["cnt"]
        ordered_labels = sorted(buckets.keys())[-8:]
        series = {c: [buckets.get(label, {}).get(c, 0) for label in ordered_labels] for c in CATEGORIES}
        totals = [sum(buckets.get(label, {}).values()) for label in ordered_labels]
        data = {"labels": ordered_labels, "series": series, "totals": totals}
    else:
        return jsonify({"error": "unknown range"}), 400

    return jsonify(data)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
