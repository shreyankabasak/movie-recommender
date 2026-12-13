"""Let users suggest movies that are missing, with checks before anything is shown."""
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUBMISSIONS_DB = ROOT / "data" / "submissions.db"
MOVIES_DB = ROOT / "data" / "movies.db"

LANGUAGE_CODES = {"Hindi": "hi", "English": "en"}
MIN_TITLE, MAX_TITLE = 2, 100
MIN_OVERVIEW, MAX_OVERVIEW = 30, 500
FIRST_YEAR = 1900
MAX_GENRES = 4
MAX_PER_HOUR = 20          # suggestions the whole site accepts per hour

LINK_PATTERN = re.compile(
    r"(https?://|www\.|\b[a-z0-9-]+\.(com|net|org|in|io|co|xyz|ru|cn)\b|@\w+\.\w+)",
    re.IGNORECASE,
)


def _connect(db_path=SUBMISSIONS_DB):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS submissions (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               title TEXT NOT NULL,
               year INTEGER NOT NULL,
               language TEXT NOT NULL,
               genres TEXT NOT NULL,
               overview TEXT NOT NULL,
               status TEXT NOT NULL DEFAULT 'pending',
               created_at TEXT NOT NULL
           )"""
    )
    return conn


def _clean(text):
    return " ".join(str(text or "").split())


def _normalise_title(title):
    """Lower-case and remove punctuation so 'Big  Polio!' equals 'big polio'."""
    return " ".join(re.sub(r"[^\w]+", " ", title.lower()).split())


def _looks_like_spam(text):
    if re.search(r"(.)\1{5,}", text):            # the same character 6+ times in a row
        return True
    letters = re.sub(r"[\W\d_]", "", text.lower())
    if len(letters) < 2:
        return True
    return len(letters) >= 10 and len(set(letters)) < 5   # very few different letters


def _exists_in_movies(wanted, year, movies_db):
    if not Path(movies_db).exists():
        return False
    conn = sqlite3.connect(movies_db)
    rows = conn.execute(
        "SELECT title FROM movies WHERE substr(release_date, 1, 4) = ?", (str(year),)
    ).fetchall()
    conn.close()
    return any(_normalise_title(r[0] or "") == wanted for r in rows)


def _exists_in_submissions(wanted, year, db_path):
    conn = _connect(db_path)
    rows = conn.execute(
        "SELECT title FROM submissions WHERE year = ? AND status IN ('pending', 'approved')",
        (year,),
    ).fetchall()
    conn.close()
    return any(_normalise_title(r["title"]) == wanted for r in rows)


def _recent_count(db_path):
    since = (datetime.now() - timedelta(hours=1)).isoformat(timespec="seconds")
    conn = _connect(db_path)
    n = conn.execute("SELECT COUNT(*) FROM submissions WHERE created_at >= ?", (since,)).fetchone()[0]
    conn.close()
    return n


def validate_submission(title, year, language, genres, overview, valid_genres,
                        movies_db=MOVIES_DB, db_path=SUBMISSIONS_DB,
                        max_per_hour=MAX_PER_HOUR):
    """Return a list of problems in plain English. An empty list means it is fine."""
    problems = []
    title = _clean(title)
    overview = _clean(overview)
    genres = [g for g in (genres or []) if g]

    if not MIN_TITLE <= len(title) <= MAX_TITLE:
        problems.append(f"The title must be {MIN_TITLE} to {MAX_TITLE} characters long.")
    if not MIN_OVERVIEW <= len(overview) <= MAX_OVERVIEW:
        problems.append(f"The description must be {MIN_OVERVIEW} to {MAX_OVERVIEW} characters long.")

    try:
        year = int(year)
    except (TypeError, ValueError):
        year = None
    if year is None or not FIRST_YEAR <= year <= datetime.now().year + 1:
        problems.append("Please enter a valid release year.")

    if language not in LANGUAGE_CODES.values():
        problems.append("Please pick a language.")

    if not genres:
        problems.append("Please pick at least one genre.")
    elif len(genres) > MAX_GENRES:
        problems.append(f"Please pick no more than {MAX_GENRES} genres.")
    elif any(g not in valid_genres for g in genres):
        problems.append("One of the genres is not valid.")

    for label, text in (("title", title), ("description", overview)):
        if not text:
            continue
        if LINK_PATTERN.search(text):
            problems.append(f"Please remove links and website names from the {label}.")
        elif _looks_like_spam(text):
            problems.append(f"The {label} does not look like real text.")

    if problems:                       # fix the basics before checking the databases
        return problems

    wanted = _normalise_title(title)
    if _exists_in_movies(wanted, year, movies_db):
        problems.append("This movie is already in our collection.")
    elif _exists_in_submissions(wanted, year, db_path):
        problems.append("Someone already suggested this movie. Thank you!")
    elif _recent_count(db_path) >= max_per_hour:
        problems.append("We received a lot of suggestions just now. Please try again later.")
    return problems


def submit_movie(title, year, language, genres, overview, valid_genres,
                 movies_db=MOVIES_DB, db_path=SUBMISSIONS_DB, max_per_hour=MAX_PER_HOUR):
    """Check and save a suggestion as 'pending'. Returns a list of problems (empty = saved)."""
    problems = validate_submission(title, year, language, genres, overview, valid_genres,
                                   movies_db, db_path, max_per_hour)
    if problems:
        return problems
    conn = _connect(db_path)
    with conn:
        conn.execute(
            "INSERT INTO submissions (title, year, language, genres, overview, status, created_at) "
            "VALUES (?,?,?,?,?, 'pending', ?)",
            (_clean(title), int(year), language, ", ".join(genres), _clean(overview),
             datetime.now().isoformat(timespec="seconds")),
        )
    conn.close()
    return []


def list_pending(db_path=SUBMISSIONS_DB):
    conn = _connect(db_path)
    rows = conn.execute("SELECT * FROM submissions WHERE status = 'pending' ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def set_status(submission_id, status, db_path=SUBMISSIONS_DB):
    if status not in ("pending", "approved", "rejected"):
        raise ValueError("status must be pending, approved or rejected")
    conn = _connect(db_path)
    with conn:
        conn.execute("UPDATE submissions SET status = ? WHERE id = ?", (status, int(submission_id)))
    conn.close()


def get_approved_movies(genres=None, language=None, db_path=SUBMISSIONS_DB):
    """Approved suggestions, in the same shape as search_movies results."""
    wanted = [g.lower() for g in (genres or [])]
    conn = _connect(db_path)
    rows = conn.execute("SELECT * FROM submissions WHERE status = 'approved' ORDER BY id DESC").fetchall()
    conn.close()

    movies = []
    for r in rows:
        have = [g.strip().lower() for g in r["genres"].split(",")]
        if language and r["language"] != language:
            continue
        if any(g not in have for g in wanted):
            continue
        movies.append({
            "id": -r["id"],            # negative id so it never clashes with a real movie
            "title": r["title"],
            "overview": r["overview"],
            "genres": r["genres"],
            "rating": 0.0,
            "votes": 0,
            "release_date": f'{r["year"]}-01-01',
            "language": r["language"],
            "poster_url": None,
            "score": 6.5,
        })
    return movies