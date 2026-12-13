import sys
import html
from pathlib import Path

import streamlit as st

# Let the app find the "src" folder when run with: streamlit run app/streamlit_app.py
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.search import list_genres, search_movies
from src.mood import recommend, FEEL_MOODS, _detect_language, _normalise
from src.feedback import add_feedback, get_summary, get_comments, rerank
from datetime import date
from src.submissions import submit_movie, get_approved_movies

LANGUAGES = {"Any language": None, "Hindi": "hi", "English": "en"}
MIXED_LANGS = [code for code in LANGUAGES.values() if code]
PAGE_SIZE = 12
POOL = 300
MOOD_CHOICES = ["Not sure"] + list(FEEL_MOODS.keys())

st.set_page_config(page_title="Mood Movies", page_icon="🎬", layout="wide")

# Show the thank-you message after a rating was sent
if st.session_state.pop("thanks", False):
    st.toast("Thank you! Your feedback was saved.", icon="🎉")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;700&family=Poppins:wght@400;500;600&display=swap');
html, body, .stApp { font-family: 'Poppins', 'Segoe UI', sans-serif; }
#MainMenu, footer { visibility: hidden; }

.hero {
  background: linear-gradient(135deg, #FFD3B6 0%, #FFB3C1 55%, #FF9E7A 100%);
  border-radius: 28px; padding: 2.2rem 2rem; margin-bottom: 1.2rem;
}
.hero h1 {
  font-family: 'Fredoka', 'Poppins', sans-serif; font-weight: 700;
  font-size: clamp(2.2rem, 5vw, 3.6rem); color: #3B1F2B; margin: 0; line-height: 1.1;
}
.hero p { color: #5A2E3F; font-size: 1.1rem; margin: .6rem 0 0 0; }

button[data-baseweb="tab"] p {
  font-family: 'Fredoka', 'Poppins', sans-serif; font-size: 1.15rem; font-weight: 700;
}
.stButton > button, .stFormSubmitButton > button {
  background: #D6336C; color: #FFFFFF; border: 2px solid #D6336C; border-radius: 999px;
  font-weight: 600; padding: .55rem 1.6rem;
}
.stButton > button:hover, .stFormSubmitButton > button:hover { background: #B0245A; border-color: #B0245A; color: #FFFFFF; }

/* the "Ratings and reviews" button is outlined so it looks different from "Rate this movie" */
[class*="st-key-rev_"] .stButton > button { background: #FFFFFF; color: #B0245A; }
[class*="st-key-rev_"] .stButton > button:hover { background: #FFE3D3; color: #B0245A; border-color: #D6336C; }

.section-title {
  font-family: 'Fredoka', 'Poppins', sans-serif; font-weight: 700; font-size: 1.6rem;
  color: #3B1F2B; margin: 1.4rem 0 .8rem 0;
}
.card {
  background: #FFFFFF; border-radius: 22px; overflow: hidden;
  box-shadow: 0 6px 18px rgba(214, 51, 108, .18); margin-bottom: .5rem;
}
.poster {
  width: 100%; aspect-ratio: 2 / 3; background-size: cover; background-position: center;
}
.card-body { padding: .9rem 1rem 1rem 1rem; }
.title { font-family: 'Fredoka', 'Poppins', sans-serif; font-weight: 700; font-size: 1.2rem; color: #3B1F2B; line-height: 1.2; }
.meta { margin: .45rem 0; color: #5A2E3F; font-size: .9rem; display: flex; gap: .5rem; align-items: center; flex-wrap: wrap; }
.badge { background: #D6336C; color: #FFFFFF; font-weight: 600; padding: .1rem .6rem; border-radius: 999px; }
.chips { display: flex; flex-wrap: wrap; gap: .3rem; margin-bottom: .5rem; }
.chip { background: #FFE3D3; color: #7A2E1D; font-size: .78rem; font-weight: 500; padding: .15rem .6rem; border-radius: 999px; }
.desc {
  color: #3B1F2B; font-size: .88rem; line-height: 1.45; margin: 0;
  display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden;
}
.message {
  background: #FFE3D3; color: #3B1F2B; border-left: 6px solid #D6336C;
  border-radius: 14px; padding: .9rem 1.1rem; font-size: 1.05rem; font-weight: 500; margin: .8rem 0 1.2rem 0;
}

/* ratings and reviews window */
.big-rating {
  font-family: 'Fredoka', 'Poppins', sans-serif; font-weight: 700; font-size: 2.4rem; color: #3B1F2B; line-height: 1.1;
}
.big-rating span { font-family: 'Poppins', sans-serif; font-weight: 500; font-size: 1rem; color: #5A2E3F; }
.review {
  background: #FFF4EC; border-radius: 16px; padding: .8rem 1rem; margin-bottom: .7rem;
}
.review-top { color: #B0245A; font-weight: 600; font-size: .95rem; }
.review-top small { color: #5A2E3F; font-weight: 400; }
.review-text { color: #3B1F2B; font-size: .95rem; margin: .3rem 0 0 0; line-height: 1.45; }

.credit { text-align: center; color: #5A2E3F; font-size: .85rem; margin: 2.5rem 0 1rem 0; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------------- Data helpers ----------------
@st.cache_data(show_spinner=False)
def get_genres():
    return list(list_genres())


@st.cache_data(show_spinner=False)
def run_search(genres, language):
    results = search_movies(genres=list(genres), language=language, limit=POOL)
    return [dict(m) for m in results]


@st.cache_data(show_spinner="Finding movies for you...")
def run_mood(text, language):
    detected = language or _detect_language(_normalise(text))
    codes = [detected] if detected else MIXED_LANGS
    results = [dict(recommend(text, limit=POOL, language=c)) for c in codes]
    base = results[0]
    return {
        "message": base.get("message") or "",
        "mood": base.get("mood"),
        "lists": [[dict(m) for m in r["movies"]] for r in results],
    }


def interleave(lists):
    """Mix several lists one by one: hindi, english, hindi, english, ..."""
    out = []
    longest = max((len(items) for items in lists), default=0)
    for i in range(longest):
        for items in lists:
            if i < len(items):
                out.append(items[i])
    return out


def genre_list(m):
    g = m.get("genres") or ""
    if isinstance(g, (list, tuple)):
        return [x for x in g if x]
    return [x.strip() for x in str(g).split(",") if x.strip()]


# ---------------- Pop-up windows ----------------
@st.dialog("Rate this movie")
def rate_dialog(m, default_mood):
    st.markdown(f"**{m.get('title', '')}**")
    start = MOOD_CHOICES.index(default_mood) if default_mood in MOOD_CHOICES else 0
    with st.form(f"rate_form_{m['id']}"):
        rating = st.slider("Your rating (1 = poor, 5 = excellent)", 1, 5, 4)
        mood = st.selectbox("How were you feeling when you watched it?", MOOD_CHOICES, index=start)
        comment = st.text_area(
            "Your review (optional). Anyone can read it, so no personal details.",
            max_chars=300, height=110,
        )
        sent = st.form_submit_button("Send feedback")
    if sent:
        add_feedback(m["id"], rating, comment, None if mood == "Not sure" else mood)
        st.session_state["thanks"] = True
        st.rerun()   # closes the window


@st.dialog("Ratings and reviews")
def reviews_dialog(m):
    st.markdown(f"**{m.get('title', '')}**")
    summary = get_summary(m["id"])
    if not summary["count"]:
        st.info("No ratings yet. Close this window and be the first to rate it!")
        return
    st.markdown(
        f'<div class="big-rating">★ {summary["average"]}'
        f'<span> / 5 &nbsp;·&nbsp; {summary["count"]} ratings</span></div>',
        unsafe_allow_html=True,
    )
    comments = get_comments(m["id"], limit=50)
    if not comments:
        st.caption("Nobody has written a review yet, only ratings.")
        return
    st.markdown("**Reviews**")
    with st.container(height=380, border=False):
        for c in comments:
            felt = f" · felt {html.escape(c['mood'])}" if c["mood"] else ""
            when = html.escape(str(c["created_at"] or "")[:10])
            st.markdown(
                f'<div class="review"><div class="review-top">★ {c["rating"]}/5'
                f'<small>{felt} · {when}</small></div>'
                f'<p class="review-text">{html.escape(c["comment"])}</p></div>',
                unsafe_allow_html=True,
            )


# ---------------- Display helpers ----------------
def card_html(m):
    title = html.escape(str(m.get("title") or "Untitled"))
    year = str(m.get("release_date") or "")[:4]
    lang = str(m.get("language") or "").upper()
    overview = html.escape(str(m.get("overview") or ""))

    badge = ""
    try:
        rating = float(m.get("rating") or 0)
        if rating > 0:
            badge = f'<span class="badge">★ {rating:.1f}</span>'
    except (TypeError, ValueError):
        pass

    poster_url = m.get("poster_url")
    poster_layer = f"url('{poster_url}'), " if poster_url else ""
    bg = f"background-image: {poster_layer}linear-gradient(160deg, #FFD3B6, #FFB3C1);"

    chips = "".join(f'<span class="chip">{html.escape(g)}</span>' for g in genre_list(m)[:4])
    meta = f"{badge}<span>{year}</span><span>{lang}</span>"

    return (
        f'<div class="card"><div class="poster" style="{bg}"></div>'
        f'<div class="card-body"><div class="title">{title}</div>'
        f'<div class="meta">{meta}</div><div class="chips">{chips}</div>'
        f'<p class="desc">{overview}</p></div></div>'
    )


def render_cards(movies, prefix, default_mood=None):
    if not movies:
        st.info("No movies found for this search. Try different genres or another language.")
        return
    per_row = 4
    for start in range(0, len(movies), per_row):
        cols = st.columns(per_row)
        for col, m in zip(cols, movies[start:start + per_row]):
            with col:
                st.markdown(card_html(m), unsafe_allow_html=True)
                with st.expander("More details"):
                    st.write(m.get("overview") or "No description available.")
                    st.caption(
                        f"Genres: {', '.join(genre_list(m)) or 'n/a'}  |  "
                        f"Votes: {m.get('votes', 'n/a')}  |  Released: {m.get('release_date', 'n/a')}"
                    )
                    count = get_summary(m["id"])["count"]
                    if st.button("⭐ Rate this movie", key=f"rate_{prefix}_{m['id']}",
                                 use_container_width=True):
                        rate_dialog(m, default_mood)
                    if st.button(f"💬 Ratings and reviews ({count})", key=f"rev_{prefix}_{m['id']}",
                                 use_container_width=True):
                        reviews_dialog(m)


def section_title(text):
    st.markdown(f'<div class="section-title">{html.escape(text)}</div>', unsafe_allow_html=True)


# ---------------- Page ----------------
st.markdown(
    '<div class="hero"><h1>🎬 Mood Movies</h1>'
    "<p>Find your next movie by genre or by how you feel. New releases included.</p></div>",
    unsafe_allow_html=True,
)

lang_label = st.selectbox("Language", list(LANGUAGES), index=0)
language = LANGUAGES[lang_label]

tab_genre, tab_mood, tab_submit = st.tabs(["🎭 Search by genre", "💭 Tell me your mood", "➕ Suggest a movie"])

with tab_genre:
    all_genres = get_genres()
    chosen = st.multiselect(
        "Pick one or more genres",
        all_genres,
        default=["Comedy"] if "Comedy" in all_genres else [],
    )

    signature = (tuple(chosen), language)
    if st.session_state.get("signature") != signature:
        st.session_state["signature"] = signature
        st.session_state["limit"] = PAGE_SIZE

    if not chosen:
        st.info("Pick at least one genre to see movies.")
    else:
        codes = [language] if language else MIXED_LANGS
        lists = [rerank(run_search(tuple(chosen), c)) for c in codes]
        community = rerank(get_approved_movies(chosen, language))
        if community:
            lists.append(community)
        all_movies = interleave(lists)

        limit = st.session_state["limit"]
        st.caption(f"Showing {min(limit, len(all_movies))} of {len(all_movies)} movies")
        render_cards(all_movies[:limit], "genre")
        if limit < len(all_movies):
            if st.button("Show more movies", key="genre_more"):
                st.session_state["limit"] += PAGE_SIZE
                st.rerun()

with tab_mood:
    with st.form("mood_form"):
        text = st.text_input(
            "How do you feel, or what do you want to watch?",
            placeholder='Try: "I am sad", "psychological horror", "hindi comedy"',
        )
        submitted = st.form_submit_button("Find my movies")
    if submitted and text.strip():
        st.session_state["mood_query"] = text.strip()
        st.session_state["mood_limit"] = PAGE_SIZE

    query = st.session_state.get("mood_query")
    if query:
        result = run_mood(query, language)
        mood = result["mood"]
        lists = [rerank(items, mood) for items in result["lists"]]
        movies = interleave(lists)

        st.markdown(f'<div class="message">{html.escape(result["message"])}</div>', unsafe_allow_html=True)

        limit = st.session_state.get("mood_limit", PAGE_SIZE)
        section_title("Top picks for you")
        render_cards(movies[:PAGE_SIZE], "mood", mood)

        more = movies[PAGE_SIZE:limit]
        if more:
            section_title("More movies you might like")
            render_cards(more, "mood", mood)
        if limit < len(movies):
            if st.button("Show more movies", key="mood_more"):
                st.session_state["mood_limit"] = limit + PAGE_SIZE
                st.rerun()
    else:
        st.info("Type a feeling or a request above and press the button.")

st.markdown(
    '<div class="credit">This product uses the TMDB API but is not endorsed or certified by TMDB.</div>',
    unsafe_allow_html=True,
)

with tab_submit:
    section_title("Is a movie missing? Suggest it!")
    st.write("Tell us about a movie you could not find. We check every suggestion before it appears on the site.")
    form_languages = {name: code for name, code in LANGUAGES.items() if code}
    with st.form("submit_form"):
        s_title = st.text_input("Movie title", max_chars=100)
        c1, c2 = st.columns(2)
        s_year = c1.number_input("Release year", min_value=1900, max_value=date.today().year + 1,
                                 value=date.today().year, step=1)
        s_lang_label = c2.selectbox("Language", list(form_languages))
        s_genres = st.multiselect("Genres (pick 1 to 4)", get_genres(), max_selections=4)
        s_overview = st.text_area("Short description (30 to 500 characters, no links)",
                                  max_chars=500, height=120)
        s_sent = st.form_submit_button("Send suggestion")

    if s_sent:
        count = st.session_state.get("suggest_count", 0)
        if count >= 3:
            st.warning("You have already sent 3 suggestions during this visit. Thank you!")
        else:
            problems = submit_movie(s_title, s_year, form_languages[s_lang_label],
                                    s_genres, s_overview, get_genres())
            if problems:
                for p in problems:
                    st.error(p)
            else:
                st.session_state["suggest_count"] = count + 1
                st.success("Thank you! Your suggestion was received and will appear after we check it.")