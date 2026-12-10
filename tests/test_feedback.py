import pytest

from src.feedback import add_feedback, get_summary, get_boosts, get_comments, rerank


def test_add_and_summary(tmp_path):
    db = tmp_path / "fb.db"
    add_feedback(1, 5, "Loved it", "sad", db_path=db)
    add_feedback(1, 3, "", None, db_path=db)
    summary = get_summary(1, db_path=db)
    assert summary["count"] == 2
    assert summary["average"] == 4.0


def test_bad_rating_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        add_feedback(1, 9, db_path=tmp_path / "fb.db")


def test_no_feedback_keeps_order(tmp_path):
    movies = [{"id": 1, "score": 7.0}, {"id": 2, "score": 7.2}]
    out = rerank(movies, "sad", db_path=tmp_path / "fb.db")
    assert [m["id"] for m in out] == [2, 1]


def test_high_ratings_move_movie_up(tmp_path):
    db = tmp_path / "fb.db"
    for _ in range(5):
        add_feedback(1, 5, "", "sad", db_path=db)
    movies = [{"id": 2, "score": 7.2}, {"id": 1, "score": 7.0}]
    out = rerank(movies, "sad", db_path=db)
    assert out[0]["id"] == 1


def test_other_mood_counts_less(tmp_path):
    db = tmp_path / "fb.db"
    for _ in range(5):
        add_feedback(1, 5, "", "happy", db_path=db)
    assert get_boosts("happy", db_path=db)[1] > get_boosts("sad", db_path=db)[1]


def test_comments_are_listed_newest_first(tmp_path):
    db = tmp_path / "fb.db"
    add_feedback(1, 4, "first", "sad", db_path=db)
    add_feedback(1, 5, "", "sad", db_path=db)
    add_feedback(1, 3, "second", None, db_path=db)
    comments = get_comments(1, db_path=db)
    assert [c["comment"] for c in comments] == ["second", "first"]