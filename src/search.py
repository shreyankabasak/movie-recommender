"""Genre and language search for the movie database."""
import sqlite3
from datetime import date
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "movies.db"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"

# Ranking settings
PRIOR_VOTES = 50       # votes needed before we fully trust a movie's own rating
RECENCY_WEIGHT = 1.5   # bonus points for brand new movies
RECENCY_HALF_LIFE = 3  # years after which the new-movie bonus halves


def get_connection(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _age_in_years(release_date):
    try:
        released = date.fromisoformat(release_date)
    except (TypeError, ValueError):
        return 50.0
    return max((date.today() - released).days / 365.25, 0.0)


def list_genres(db_path=DB_PATH):
    """Return every genre name found in the database, sorted."""
    conn = get_connection(db_path)
    rows = conn.execute("SELECT DISTINCT genres FROM movies WHERE genres != ''").fetchall()
    conn.close()
    names = set()
    for row in rows:
        for name in row["genres"].split(","):
            if name.strip():
                names.add(name.strip())
    return sorted(names)


def search_movies(genres=None, language=None, min_rating=0.0, min_votes=3,
                  limit=20, offset=0, db_path=DB_PATH):
    """Find movies by genre(s) and language, best and newest first.

    genres   : list like ["Horror", "Thriller"]; a movie must have ALL of them
    language : "hi", "en", ... or None for all languages
    """
    sql = ("SELECT * FROM movies WHERE poster_path IS NOT NULL AND poster_path != '' "
           "AND votes >= ? AND rating >= ?")
    params = [min_votes, min_rating]

    for genre in genres or []:
        sql += " AND genres LIKE ?"
        params.append(f"%{genre}%")
    if language:
        sql += " AND language = ?"
        params.append(language)

    conn = get_connection(db_path)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    if not rows:
        return []

    average_rating = sum(r["rating"] for r in rows) / len(rows)

    results = []
    for r in rows:
        v, rating = r["votes"], r["rating"]
        # Fair rating: movies with few votes are pulled toward the average
        fair = (v / (v + PRIOR_VOTES)) * rating + (PRIOR_VOTES / (v + PRIOR_VOTES)) * average_rating
        # Newer movies get a bonus that fades with age
        bonus = RECENCY_WEIGHT * 0.5 ** (_age_in_years(r["release_date"]) / RECENCY_HALF_LIFE)
        results.append({
            "id": r["id"],
            "title": r["title"],
            "overview": r["overview"],
            "genres": r["genres"],
            "rating": r["rating"],
            "votes": r["votes"],
            "release_date": r["release_date"],
            "language": r["language"],
            "poster_url": POSTER_BASE + r["poster_path"],
            "score": round(fair + bonus, 3),
        })

    results.sort(key=lambda m: m["score"], reverse=True)
    return results[offset:offset + limit]


if __name__ == "__main__":
    print("Genres:", ", ".join(list_genres()))
    print()
    for movie in search_movies(genres=["Horror", "Thriller"], limit=10):
        print(f'{movie["title"]} ({movie["release_date"][:4]}) '
              f'rating {movie["rating"]} | {movie["genres"]} | score {movie["score"]}')