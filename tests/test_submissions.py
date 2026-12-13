import sqlite3

from src.submissions import (
    submit_movie, list_pending, set_status, get_approved_movies,
)

GENRES = ["Comedy", "Drama", "Horror"]
GOOD = dict(
    title="My Lost Garden", year=2025, language="en", genres=["Drama"],
    overview="A quiet drama about a woman who rebuilds her late father's garden.",
    valid_genres=GENRES,
)


def paths(tmp_path):
    movies = tmp_path / "movies.db"
    conn = sqlite3.connect(movies)
    conn.execute("CREATE TABLE movies (id INTEGER PRIMARY KEY, title TEXT, overview TEXT, "
                 "genres TEXT, rating REAL, votes INTEGER, release_date TEXT, "
                 "language TEXT, poster_path TEXT)")
    conn.execute("INSERT INTO movies VALUES (1, 'Big Polio', 'x', 'Mystery', 5.0, 10, "
                 "'2026-12-09', 'en', '/a.jpg')")
    conn.commit()
    conn.close()
    return {"movies_db": movies, "db_path": tmp_path / "sub.db"}


def test_good_submission_is_saved_as_pending(tmp_path):
    p = paths(tmp_path)
    assert submit_movie(**GOOD, **p) == []
    assert len(list_pending(db_path=p["db_path"])) == 1


def test_short_title_is_rejected(tmp_path):
    assert submit_movie(**dict(GOOD, title="A"), **paths(tmp_path)) != []


def test_links_are_rejected(tmp_path):
    spam = dict(GOOD, overview="Watch it free at www.freemovies.com today, a really long text here.")
    problems = submit_movie(**spam, **paths(tmp_path))
    assert any("link" in x.lower() for x in problems)


def test_repeated_characters_are_rejected(tmp_path):
    assert submit_movie(**dict(GOOD, title="aaaaaaaaaaa"), **paths(tmp_path)) != []


def test_movie_already_in_collection_is_rejected(tmp_path):
    problems = submit_movie(**dict(GOOD, title="big  polio!", year=2026), **paths(tmp_path))
    assert any("already" in x.lower() for x in problems)


def test_same_suggestion_twice_is_rejected(tmp_path):
    p = paths(tmp_path)
    assert submit_movie(**GOOD, **p) == []
    second = submit_movie(**GOOD, **p)
    assert any("already" in x.lower() for x in second)


def test_bad_year_is_rejected(tmp_path):
    assert submit_movie(**dict(GOOD, year=1800), **paths(tmp_path)) != []


def test_unknown_genre_is_rejected(tmp_path):
    assert submit_movie(**dict(GOOD, genres=["Nonsense"]), **paths(tmp_path)) != []


def test_too_many_suggestions_per_hour(tmp_path):
    p = paths(tmp_path)
    assert submit_movie(**GOOD, **p, max_per_hour=1) == []
    other = dict(GOOD, title="Another Quiet Story")
    assert submit_movie(**other, **p, max_per_hour=1) != []


def test_only_approved_movies_are_shown(tmp_path):
    p = paths(tmp_path)
    submit_movie(**GOOD, **p)
    assert get_approved_movies(db_path=p["db_path"]) == []

    set_status(list_pending(db_path=p["db_path"])[0]["id"], "approved", db_path=p["db_path"])
    shown = get_approved_movies(["Drama"], "en", db_path=p["db_path"])
    assert len(shown) == 1 and shown[0]["title"] == "My Lost Garden" and shown[0]["id"] < 0
    assert get_approved_movies(["Horror"], db_path=p["db_path"]) == []