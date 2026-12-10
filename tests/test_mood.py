from src.mood import recommend


def test_feel_mode_sad():
    r = recommend("I am sad right now")
    assert r["mode"] == "feel"
    assert r["mood"] == "sad"
    assert len(r["movies"]) > 0


def test_direct_horror():
    r = recommend("I want to watch a horror movie")
    assert r["mode"] == "direct"
    assert all("Horror" in m["genres"] for m in r["movies"])


def test_two_genres():
    r = recommend("horror thriller")
    assert r["mode"] == "direct"
    assert all("Horror" in m["genres"] and "Thriller" in m["genres"] for m in r["movies"])


def test_sad_ending_request_is_direct():
    r = recommend("I want to watch a sad ending movie")
    assert r["mode"] == "direct"
    assert "Drama" in r["genres"]


def test_sad_but_wants_happy_movies():
    r = recommend("I'm sad, give me some happy movies")
    assert r["mode"] == "direct"
    assert "Comedy" in r["genres"]


def test_language_filter():
    r = recommend("hindi comedy movies")
    assert len(r["movies"]) > 0
    assert all(m["language"] == "hi" for m in r["movies"])


def test_unknown_text_still_returns_movies():
    r = recommend("asdfgh")
    assert r["mode"] == "default"
    assert len(r["movies"]) > 0