# app.py
# The Streamlit dashboard for our Netflix ETL project.
# Run it with: streamlit run app.py
# (run python run_pipeline.py first so the database exists)

import os
import streamlit as st
from queries import (
    DB_FILE,
    build_filter,
    get_year_range,
    get_rating_groups,
    get_totals,
    get_type_counts,
    get_titles_added_per_year,
    get_top_countries,
    get_top_genres,
    get_rating_group_counts,
    get_top_directors,
    search_titles,
)

st.set_page_config(page_title="Netflix Dashboard", layout="wide")

st.title("Netflix Movies and TV Shows Dashboard")
st.caption("Data source: Netflix Movies and TV Shows (Kaggle). Cleaned with our ETL pipeline and queried with DuckDB.")

# stop early if the database is not made yet
if not os.path.exists(DB_FILE):
    st.error("The database was not found. Please run: python run_pipeline.py")
    st.stop()

# ---------- sidebar filters ----------
st.sidebar.header("Filters")

show_type = st.sidebar.selectbox("Type", ["All", "Movie", "TV Show"])

rating_options = ["All"] + get_rating_groups()
rating_group = st.sidebar.selectbox("Rating group", rating_options)

first_year, last_year = get_year_range()
year_from, year_to = st.sidebar.slider(
    "Release year",
    min_value=int(first_year),
    max_value=int(last_year),
    value=(int(first_year), int(last_year)),
)

st.sidebar.caption(
    "Rating groups: Kids = TV-Y, TV-Y7, TV-G, G. Older Kids = TV-PG, PG. "
    "Teens = TV-14, PG-13. Adults = TV-MA, R, NC-17."
)

where, params = build_filter(show_type, rating_group, year_from, year_to)

# ---------- numbers at the top ----------
totals = get_totals(where, params)

if totals["total_titles"][0] == 0:
    st.warning("No titles match these filters. Try changing them.")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total titles", f"{totals['total_titles'][0]:,}")
col2.metric("Movies", f"{totals['movies'][0]:,}")
col3.metric("TV shows", f"{totals['tv_shows'][0]:,}")

avg_minutes = totals["avg_movie_minutes"][0]
if avg_minutes is None:
    col4.metric("Average movie length", "N/A")
else:
    col4.metric("Average movie length", f"{avg_minutes} min")

st.divider()

# ---------- row 1: type and titles added per year ----------
left, right = st.columns(2)

with left:
    st.subheader("Movies vs TV shows")
    st.bar_chart(get_type_counts(where, params), x="type", y="total", sort=False)

with right:
    st.subheader("Titles added to Netflix per year")
    st.line_chart(get_titles_added_per_year(where, params), x="year_added", y=["movies", "tv_shows"])

# ---------- row 2: countries and genres ----------
left, right = st.columns(2)

with left:
    st.subheader("Top 10 countries")
    st.caption("A title with many countries is counted once for each country. Titles with no country are left out.")
    st.bar_chart(get_top_countries(where, params), x="country", y="total", sort="-total")

with right:
    st.subheader("Top 10 genres")
    st.caption("A title can have more than one genre, so it is counted in each of its genres.")
    st.bar_chart(get_top_genres(where, params), x="genre", y="total", sort="-total")

# ---------- row 3: rating groups and directors ----------
left, right = st.columns(2)

with left:
    st.subheader("Titles by rating group")
    st.bar_chart(get_rating_group_counts(where, params), x="rating_group", y="total", sort="-total")

with right:
    st.subheader("Top 10 directors")
    st.caption("Titles with no director are left out.")
    st.dataframe(get_top_directors(where, params), hide_index=True)

st.divider()

# ---------- title search ----------
st.subheader("Search titles")
search_text = st.text_input("Type part of a title (shows the newest 100 matches)")
st.dataframe(search_titles(where, params, search_text), hide_index=True)
