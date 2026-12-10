"""Store user feedback and use it to improve movie rankings."""
import sqlite3
from datetime import datetime
from pathlib import Path

FEEDBACK_DB = Path(__file__).resolve().parent.parent / "data" / "feedback.db"

BOOST_WEIGHT = 1.0       # most points feedback can add to (or remove from) a movie's score
FULL_TRUST_RATINGS = 5   # ratings needed before feedback has its full effect
OTHER_MOOD_SHARE = 0.4   # how much ratings given in a different mood still count


def _connect(db_path=FEEDBACK_DB):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER NOT NULL,
            rating INTEGER NOT NULL,
            comment TEXT,
            mood TEXT,
            created_at TEXT
        )"""
    )
    return conn


def add_feedback(movie_id, rating, comment="", mood=None, db_path=FEEDBACK_DB):
    """Save one rating (1 to 5), an optional comment and the mood the person was in."""
    rating = int(rating)
    if not 1 <= rating <= 5:
        raise ValueError("rating must be between 1 and 5")
    comment = (comment or "").strip()[:500]
    mood = mood or None
    conn = _connect(db_path)
    with conn:
        conn.execute(
            "INSERT INTO feedback (movie_id, rating, comment, mood, created_at) VALUES (?,?,?,?,?)",
            (int(movie_id), rating, comment, mood, datetime.now().isoformat(timespec="seconds")),
        )
    conn.close()


def get_summary(movie_id, db_path=FEEDBACK_DB):
    """Return {'count': n, 'average': avg or None} for one movie."""
    conn = _connect(db_path)
    row = conn.execute(
        "SELECT COUNT(*) AS n, AVG(rating) AS avg FROM feedback WHERE movie_id = ?",
        (int(movie_id),),
    ).fetchone()
    conn.close()
    return {"count": row["n"], "average": round(row["avg"], 2) if row["avg"] is not None else None}


def get_comments(movie_id, limit=5, db_path=FEEDBACK_DB):
    """Return the newest written comments for a movie (newest first)."""
    conn = _connect(db_path)
    rows = conn.execute(
        "SELECT rating, comment, mood, created_at FROM feedback "
        "WHERE movie_id = ? AND comment IS NOT NULL AND comment != '' "
        "ORDER BY id DESC LIMIT ?",
        (int(movie_id), limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def _boost(avg, count):
    """Turn an average rating (1-5) and a count into a score change between -1 and +1."""
    trust = min(count, FULL_TRUST_RATINGS) / FULL_TRUST_RATINGS
    return BOOST_WEIGHT * ((avg - 3) / 2) * trust


def get_boosts(mood=None, db_path=FEEDBACK_DB):
    """Return {movie_id: score change}. Ratings from the same mood count fully."""
    conn = _connect(db_path)
    rows = conn.execute(
        "SELECT movie_id, mood, COUNT(*) AS n, AVG(rating) AS avg "
        "FROM feedback GROUP BY movie_id, mood"
    ).fetchall()
    conn.close()
    boosts = {}
    for r in rows:
        share = 1.0 if (mood is None or r["mood"] == mood) else OTHER_MOOD_SHARE
        boosts[r["movie_id"]] = boosts.get(r["movie_id"], 0.0) + share * _boost(r["avg"], r["n"])
    return boosts


def rerank(movies, mood=None, db_path=FEEDBACK_DB):
    """Adjust each movie's score using feedback, then sort best first."""
    boosts = get_boosts(mood, db_path)
    result = []
    for m in movies:
        m = dict(m)
        m["score"] = round(m["score"] + boosts.get(m["id"], 0.0), 3)
        result.append(m)
    result.sort(key=lambda m: m["score"], reverse=True)
    return result