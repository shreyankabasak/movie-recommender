import sys
import html
from pathlib import Path

import streamlit as st

# Let the app find the "src" folder when run with: streamlit run app/streamlit_app.py
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.search import list_genres, search_movies
from src.mood import recommend

LANGUAGES = {"Any language": None, "Hindi": "hi", "English": "en"}
PAGE_SIZE = 12

st.set_page_config(page_title="Mood Movies", page_icon="🎬", layout="wide")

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
  background: #D6336C; color: #FFFFFF; border: none; border-radius: 999px;
  font-weight: 600; padding: .55rem 1.6rem;
}
.stButton > button:hover, .stFormSubmitButton > button:hover { background: #B0245A; color: #FFFFFF; }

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
.credit { text-align: center; color: #5A2E3F; font-size: .85rem; margin: 2.5rem 0 1rem 0; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def get_genres():
    return list(list_genres())


@st.cache_data(show_spinner=False)
def run_search(genres, language, limit):
    results = search_movies(genres=list(genres), language=language, limit=limit)
    return [dict(m) for m in results]


@st.cache_data(show_spinner=False)
def run_mood(text, language, limit):
    result = dict(recommend(text, limit=limit, language=language))
    result["movies"] = [dict(m) for m in result["movies"]]
    return result


def genre_list(m):
    g = m.get("genres") or ""
    if isinstance(g, (list, tuple)):
        return [x for x in g if x]
    return [x.strip() for x in str(g).split(",") if x.strip()]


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


def render_cards(movies):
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


# ---------------- Page ----------------
st.markdown(
    '<div class="hero"><h1>🎬 Mood Movies</h1>'
    "<p>Find your next movie by genre or by how you feel. New releases included.</p></div>",
    unsafe_allow_html=True,
)

lang_label = st.selectbox("Language", list(LANGUAGES), index=0)
language = LANGUAGES[lang_label]

tab_genre, tab_mood = st.tabs(["🎭 Search by genre", "💭 Tell me your mood"])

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
        movies = run_search(tuple(chosen), language, st.session_state["limit"])
        st.caption(f"Showing {len(movies)} movies")
        render_cards(movies)
        if len(movies) >= st.session_state["limit"]:
            if st.button("Show more movies"):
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

    query = st.session_state.get("mood_query")
    if query:
        result = run_mood(query, language, 12)
        message = html.escape(str(result.get("message") or ""))
        st.markdown(f'<div class="message">{message}</div>', unsafe_allow_html=True)
        render_cards(result["movies"])
    else:
        st.info("Type a feeling or a request above and press the button.")

st.markdown(
    '<div class="credit">This product uses the TMDB API but is not endorsed or certified by TMDB.</div>',
    unsafe_allow_html=True,
)