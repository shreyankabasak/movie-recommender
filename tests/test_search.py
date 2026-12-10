from src.search import search_movies, list_genres


def test_genres_are_found():
    genres = list_genres()
    assert "Horror" in genres
    assert "Comedy" in genres


def test_genre_filter_works():
    results = search_movies(genres=["Horror"], limit=10)
    assert len(results) > 0
    assert all("Horror" in m["genres"] for m in results)


def test_two_genres_must_both_match():
    results = search_movies(genres=["Horror", "Thriller"], limit=10)
    assert all("Horror" in m["genres"] and "Thriller" in m["genres"] for m in results)


def test_language_filter_works():
    results = search_movies(genres=["Comedy"], language="hi", limit=10)
    assert len(results) > 0
    assert all(m["language"] == "hi" for m in results)


def test_limit_and_sorting():
    results = search_movies(genres=["Drama"], limit=5)
    assert len(results) <= 5
    scores = [m["score"] for m in results]
    assert scores == sorted(scores, reverse=True)