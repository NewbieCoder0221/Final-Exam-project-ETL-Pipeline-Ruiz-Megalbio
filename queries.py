# queries.py
# All the raw SQL queries used by the dashboard are here.
# We only use DuckDB and plain SQL, no pandas.
# Every function returns a dictionary of lists, like {"genre": [...], "total": [...]}
# because Streamlit can draw charts and tables from that.

import os
import duckdb

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "data", "netflix.duckdb")


def run_query(sql, params=None):
    """Run one SQL query and return the result as a dictionary of lists."""
    if params is None:
        params = []
    con = duckdb.connect(DB_FILE, read_only=True)
    result = con.execute(sql, params)
    column_names = [col[0] for col in result.description]
    rows = result.fetchall()
    con.close()

    data = {}
    for i, name in enumerate(column_names):
        data[name] = [row[i] for row in rows]
    return data


def build_filter(show_type, rating_group, year_from, year_to):
    """Make the WHERE part of the queries from the sidebar choices.
    The titles table is always called t in our queries."""
    conditions = ["t.release_year BETWEEN ? AND ?"]
    params = [year_from, year_to]

    if show_type != "All":
        conditions.append("t.type = ?")
        params.append(show_type)

    if rating_group != "All":
        conditions.append("t.rating_group = ?")
        params.append(rating_group)

    where = " AND ".join(conditions)
    return where, params


def get_year_range():
    sql = "SELECT MIN(release_year) AS first_year, MAX(release_year) AS last_year FROM titles"
    data = run_query(sql)
    return data["first_year"][0], data["last_year"][0]


def get_rating_groups():
    sql = "SELECT DISTINCT rating_group FROM titles ORDER BY rating_group"
    return run_query(sql)["rating_group"]


def get_totals(where, params):
    sql = f"""
        SELECT
            COUNT(*) AS total_titles,
            COALESCE(SUM(CASE WHEN t.type = 'Movie' THEN 1 ELSE 0 END), 0) AS movies,
            COALESCE(SUM(CASE WHEN t.type = 'TV Show' THEN 1 ELSE 0 END), 0) AS tv_shows,
            ROUND(AVG(CASE WHEN t.duration_unit = 'min' THEN t.duration_value END), 1) AS avg_movie_minutes
        FROM titles t
        WHERE {where}
    """
    return run_query(sql, params)


def get_type_counts(where, params):
    sql = f"""
        SELECT t.type AS type, COUNT(*) AS total
        FROM titles t
        WHERE {where}
        GROUP BY t.type
        ORDER BY total DESC
    """
    return run_query(sql, params)


def get_titles_added_per_year(where, params):
    # year_added can be empty for 10 titles, so we leave those out here
    sql = f"""
        SELECT
            CAST(t.year_added AS VARCHAR) AS year_added,
            SUM(CASE WHEN t.type = 'Movie' THEN 1 ELSE 0 END) AS movies,
            SUM(CASE WHEN t.type = 'TV Show' THEN 1 ELSE 0 END) AS tv_shows
        FROM titles t
        WHERE t.year_added IS NOT NULL AND {where}
        GROUP BY t.year_added
        ORDER BY t.year_added
    """
    return run_query(sql, params)


def get_top_countries(where, params):
    # 'Unknown' is left out because it is not a real country
    sql = f"""
        SELECT c.country AS country, COUNT(*) AS total
        FROM title_countries c
        JOIN titles t ON c.show_id = t.show_id
        WHERE c.country <> 'Unknown' AND {where}
        GROUP BY c.country
        ORDER BY total DESC, c.country
        LIMIT 10
    """
    return run_query(sql, params)


def get_top_genres(where, params):
    sql = f"""
        SELECT g.genre AS genre, COUNT(*) AS total
        FROM title_genres g
        JOIN titles t ON g.show_id = t.show_id
        WHERE {where}
        GROUP BY g.genre
        ORDER BY total DESC, g.genre
        LIMIT 10
    """
    return run_query(sql, params)


def get_rating_group_counts(where, params):
    sql = f"""
        SELECT t.rating_group AS rating_group, COUNT(*) AS total
        FROM titles t
        WHERE {where}
        GROUP BY t.rating_group
        ORDER BY total DESC
    """
    return run_query(sql, params)


def get_top_directors(where, params):
    # some titles have more than one director in the same cell, we count the cell as is
    sql = f"""
        SELECT t.director AS director, COUNT(*) AS total_titles
        FROM titles t
        WHERE t.director <> 'Unknown' AND {where}
        GROUP BY t.director
        ORDER BY total_titles DESC, t.director
        LIMIT 10
    """
    return run_query(sql, params)


def search_titles(where, params, search_text):
    sql = f"""
        SELECT
            t.title AS title,
            t.type AS type,
            t.country AS country,
            t.release_year AS release_year,
            t.rating AS rating,
            t.duration_text AS duration,
            CAST(t.date_added AS VARCHAR) AS date_added
        FROM titles t
        WHERE t.title ILIKE ? AND {where}
        ORDER BY t.date_added DESC NULLS LAST, t.title
        LIMIT 100
    """
    # the % signs mean "anything before or after the text"
    all_params = ["%" + search_text + "%"] + params
    return run_query(sql, all_params)
