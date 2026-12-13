# 🎬 Mood Movies: Emotion and Genre Based Movie Recommender

**🔗 Live demo: https://moodmovies-movierecommender.streamlit.app**

Tell it how you feel or what you want to watch, and get movie picks, old and new, in Hindi and English. Built with Python, SQLite, Streamlit and TMDB data.

## The problem
Finding a good movie usually means opening several sites and seeing the same old popular titles, with newer releases missing. Most sites also cannot answer "I am sad, what should I watch?". Mood Movies fixes both.

## Features
- **Search by genre and language**: pick one or more genres (for example Horror + Thriller) and get ranked results with poster, rating, year and description.
- **Tell me your mood**: type a feeling ("I am sad") to get comforting picks, or a request ("I want to watch a sad ending movie", "psychological horror", "hindi comedy") to get a direct match.
- **New releases included**: ranking mixes quality with recency, so new movies are not buried by old classics.
- **Ratings and reviews**: users rate a movie, say how they felt when watching it, and leave a review. Feedback improves future rankings, and ratings given in the same mood count more.
- **Suggest a missing movie**: a form with duplicate and spam checks. Suggestions wait for approval before they appear.
- **Pretty and readable design** with a peach and pink palette, bold fonts and high-contrast text.

## Screenshots
![Search by genre](docs/screenshots/genre.png)
![Tell me your mood](docs/screenshots/mood.png)
![Movie details](docs/screenshots/details.png)
![Rate a movie](docs/screenshots/rate.png)
![Ratings and reviews](docs/screenshots/reviews.png)
![Suggest a movie](docs/screenshots/suggest.png)

## How it works
1. **Data**: movies are fetched from the TMDB API in Google Colab (`notebooks/01_fetch_movies.ipynb`) and saved into a SQLite database. Running it again only adds movies from the last 30 days.
2. **Ranking**: each movie gets a fair rating (movies with few votes are pulled toward the average) plus a bonus for recent releases that fades with age.
3. **Mood understanding**: simple rules map feelings to genres and detect requests, themes and languages in the typed sentence.
4. **Learning from users**: ratings are stored separately and slightly raise or lower each movie's score.
5. **Safety**: reviews are escaped before display, and suggestions are checked for links, spam, duplicates and rate limits.

## Tech stack
Python, SQLite, Streamlit, pytest, TMDB API, Google Colab, Git and GitHub.

## Run it on your computer
1. Install the requirements:
```
pip install -r requirements.txt
```
2. Get a free TMDB API key, open `notebooks/01_fetch_movies.ipynb` in Google Colab, add the key as a secret named `TMDB_API_KEY`, run it, and place the resulting `movies.db` inside the `data/` folder. (The database is not stored in this repo because of its size.)
3. Start the website:
```
streamlit run app/streamlit_app.py
```
4. Run the tests:
```
python -m pytest
```

## Project structure
```
app/streamlit_app.py     the website
src/search.py            genre and language search with ranking
src/mood.py              feeling and request understanding
src/feedback.py          ratings, reviews and feedback-based ranking
src/submissions.py       suggest-a-movie checks and approval
notebooks/               Colab notebook that fetches data
tests/                   automated tests
```

## How it was built (SDLC)
Requirements and design first, then modular code, version control with Git from day one, automated tests for every module, and iterative improvements based on my own testing.

## Roadmap
- Live deployment and daily automatic updates of new releases
- K-dramas, C-dramas and more languages
- Smarter mood matching with language models

---
This product uses the TMDB API but is not endorsed or certified by TMDB.