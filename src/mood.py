"""Turn a sentence like "I am sad" or "I want a psychological thriller" into movie picks."""
import re

from src.search import search_movies

# ---------- Mode A: "I feel ..." -> movies that lift or suit the mood ----------
FEEL_MOODS = {
    "sad": (["Comedy", "Family", "Animation", "Romance"],
            "Feeling sad? Here are comforting, feel-good picks to lift your mood."),
    "happy": (["Adventure", "Comedy", "Romance", "Music"],
              "Great mood! Here are fun, adventurous picks to match it."),
    "stressed": (["Comedy", "Animation", "Family"],
                 "Here are light, easy watches to help you unwind."),
    "bored": (["Thriller", "Action", "Mystery"],
              "Here are gripping picks to shake off the boredom."),
    "angry": (["Action", "Crime", "Comedy"],
              "Here are high-energy picks to let it all out."),
    "lonely": (["Romance", "Family", "Comedy"],
               "Here are warm, heartfelt picks for company."),
    "tired": (["Comedy", "Animation", "Family"],
              "Here are easy, cozy watches that need no effort."),
    "romantic": (["Romance", "Comedy"],
                 "Here are romantic picks for your mood."),
    "curious": (["Documentary", "Mystery", "Science Fiction"],
                "Here are thought-provoking picks to feed your curiosity."),
}

FEEL_WORDS = {
    "sad": ["sad", "down", "depressed", "unhappy", "heartbroken", "crying", "upset", "gloomy"],
    "happy": ["happy", "great", "excited", "joyful", "cheerful", "good mood", "amazing"],
    "stressed": ["stressed", "anxious", "overwhelmed", "tense", "worried", "nervous"],
    "bored": ["bored", "boring", "nothing to do"],
    "angry": ["angry", "furious", "annoyed", "frustrated", "irritated"],
    "lonely": ["lonely", "alone", "isolated"],
    "tired": ["tired", "exhausted", "sleepy", "drained"],
    "romantic": ["romantic", "in love"],
    "curious": ["curious", "thoughtful", "reflective"],
}

# ---------- Mode B: "I want to watch ..." -> match the request directly ----------
GENRE_WORDS = {
    "Horror": ["horror", "scary", "ghost", "haunted", "spooky"],
    "Thriller": ["thriller", "thrillers", "suspense"],
    "Comedy": ["comedy", "comedies", "funny", "laugh", "hilarious"],
    "Romance": ["romance", "romantic", "love story", "love stories"],
    "Action": ["action"],
    "Science Fiction": ["sci-fi", "scifi", "science fiction", "alien"],
    "Drama": ["drama", "dramas"],
    "Crime": ["crime", "gangster", "heist"],
    "Mystery": ["mystery", "detective", "whodunit"],
    "Animation": ["animation", "animated", "cartoon"],
    "Family": ["family", "kids"],
    "Fantasy": ["fantasy", "magic"],
    "Adventure": ["adventure"],
    "War": ["war"],
    "History": ["history", "historical"],
    "Documentary": ["documentary", "documentaries"],
    "Music": ["musical", "music"],
    "Western": ["western", "cowboy"],
}

# Themes that are not genres in the database: we look for clue words in the story text
THEMES = {
    "sad": {
        "pattern": r"sad (?:ending|endings|movie|movies|film|films|story|stories)"
                   r"|tearjerker|heartbreaking|tragic|emotional|make me cry|cry",
        "keywords": ["death", "dies", "died", "loss", "lost", "grief", "tragic", "tragedy",
                     "funeral", "cancer", "goodbye", "heartbreak", "sacrifice", "lonely",
                     "mourning", "terminal", "farewell", "widow", "orphan"],
        "fallback_genres": ["Drama"],
    },
    "psychological": {
        "pattern": r"psycholog\w*|mind[- ]?bending",
        "keywords": ["mind", "psycholog", "obsess", "paranoi", "madness", "insane",
                     "delusion", "sanity", "haunt", "manipulat", "identity", "memory",
                     "hallucinat", "twisted", "disturb"],
        "fallback_genres": ["Thriller", "Mystery"],
    },
    "happy": {
        "pattern": r"happy (?:ending|endings|movie|movies|film|films)"
                   r"|feel[- ]good|uplifting|light[- ]?hearted",
        "keywords": ["love", "friend", "hope", "together", "joy", "dream", "family", "celebrat"],
        "fallback_genres": ["Comedy", "Family"],
    },
}

DIRECT_PATTERN = re.compile(
    r"\b(?:want|wanna|like|love) to (?:watch|see)\b|\bshow me\b|\bgive me\b"
    r"|\blooking for\b|\bsuggest\b|\brecommend\b|\bi want\b|\bin the mood for\b"
)

LANGUAGE_WORDS = {
    "hi": ["hindi", "bollywood"],
    "en": ["english", "hollywood"],
}


def _normalise(text):
    return " ".join(text.lower().replace("\u2019", "'").split())


def _word(w, text):
    return re.search(r"\b" + re.escape(w) + r"\b", text)


def _detect_language(text):
    for code, words in LANGUAGE_WORDS.items():
        if any(_word(w, text) for w in words):
            return code
    return None


def _detect_feel_mood(text):
    """Return the mood word that appears first in the sentence, or None."""
    best = None
    for mood, words in FEEL_WORDS.items():
        for w in words:
            m = _word(w, text)
            if m and (best is None or m.start() < best[0]):
                best = (m.start(), mood)
    return best[1] if best else None


def _detect_direct(text):
    """Find genres and themes the person asked for directly."""
    found = []
    for genre, words in GENRE_WORDS.items():
        positions = [m.start() for w in words if (m := _word(w, text))]
        if positions:
            found.append((min(positions), genre))
    genres = [g for _, g in sorted(found)]

    themes, keywords, fallback = [], [], []
    for name, theme in THEMES.items():
        if re.search(r"\b(?:" + theme["pattern"] + r")\b", text):
            themes.append(name)
            keywords += theme["keywords"]
            fallback += [g for g in theme["fallback_genres"] if g not in fallback]
    if not genres:
        genres = fallback
    return genres, keywords, themes


def _search_all(genres, language, pool=300):
    """Search for ALL genres; if too few movies match, drop the last genre and retry."""
    g = list(genres)
    while True:
        results = search_movies(genres=g, language=language, limit=pool)
        if len(results) >= 5 or len(g) <= 1:
            return results, g
        g = g[:-1]


def _keyword_hits(movie, keywords):
    text = movie["overview"].lower()
    return sum(1 for k in keywords if k in text)


def _feel_recommend(mood, language, limit):
    genres, message = FEEL_MOODS[mood]
    merged = {}
    for genre in genres:
        for m in search_movies(genres=[genre], language=language,
                               min_rating=6.0, min_votes=20, limit=max(40, limit)):
            if m["id"] in merged:
                merged[m["id"]]["score"] += 0.5   # matches more than one comfort genre
            else:
                merged[m["id"]] = m
    movies = sorted(merged.values(), key=lambda m: m["score"], reverse=True)[:limit]
    return {"mode": "feel", "mood": mood, "genres": genres, "language": language,
            "message": message, "movies": movies}


def _direct_recommend(genres, keywords, themes, language, limit):
    pool, used = _search_all(genres, language)
    if keywords:
        for m in pool:
            m["hits"] = _keyword_hits(m, keywords)
        matched = [m for m in pool if m["hits"] > 0]
        if len(matched) >= limit:
            pool = matched
        for m in pool:
            m["score"] = round(m["score"] + min(m["hits"], 3), 3)
        pool.sort(key=lambda m: m["score"], reverse=True)
    message = "Showing " + " + ".join(used) + " movies"
    if themes:
        message += " with " + ", ".join(themes) + " themes"
    return {"mode": "direct", "mood": None, "genres": used, "language": language,
            "message": message + ".", "movies": pool[:limit]}


def recommend(text, limit=10, language=None):
    """Main function: take what the person typed and return movie suggestions."""
    t = _normalise(text)
    language = language or _detect_language(t)
    genres, keywords, themes = _detect_direct(t)
    feel = _detect_feel_mood(t)

    wants_direct = bool(DIRECT_PATTERN.search(t)) or bool(themes) or (bool(genres) and not feel)

    if wants_direct and genres:
        return _direct_recommend(genres, keywords, themes, language, limit)
    if feel:
        return _feel_recommend(feel, language, limit)
    movies = search_movies(language=language, min_votes=50, limit=limit)
    return {"mode": "default", "mood": None, "genres": [], "language": language,
            "message": "I could not tell the mood or genre, so here are top picks.",
            "movies": movies}


if __name__ == "__main__":
    examples = [
        "I am sad right now",
        "I want to watch a sad ending movie",
        "I'm sad, give me some happy movies",
        "psychological horror",
        "hindi comedy movies",
        "I am bored",
    ]
    for sentence in examples:
        result = recommend(sentence, limit=5)
        print(f'\n"{sentence}"  ->  mode: {result["mode"]}')
        print(result["message"])
        for m in result["movies"]:
            print(f'   {m["title"]} ({m["release_date"][:4]}) {m["rating"]} | {m["genres"]}')