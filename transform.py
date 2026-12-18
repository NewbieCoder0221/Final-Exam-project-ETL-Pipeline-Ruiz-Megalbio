# transform.py
# Step 2 of the pipeline: TRANSFORM
# We clean the raw data using SQL and make 3 clean parquet files:
#   clean_titles.parquet     -> one row per movie / tv show
#   clean_genres.parquet     -> one row per title per genre
#   clean_countries.parquet  -> one row per title per country

import os
import duckdb

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_PARQUET = os.path.join(BASE_DIR, "data", "raw_netflix.parquet")
TITLES_PARQUET = os.path.join(BASE_DIR, "data", "clean_titles.parquet")
GENRES_PARQUET = os.path.join(BASE_DIR, "data", "clean_genres.parquet")
COUNTRIES_PARQUET = os.path.join(BASE_DIR, "data", "clean_countries.parquet")


def transform():
    con = duckdb.connect()

    # ---------- clean titles table ----------
    # step1: trim the spaces, fix the 3 rows where the duration is inside the rating column
    # step2: make the new columns (dates, duration number, rating group)
    con.execute(f"""
        COPY (
            WITH step1 AS (
                SELECT
                    TRIM(show_id) AS show_id,
                    TRIM(type) AS type,
                    TRIM(title) AS title,
                    COALESCE(NULLIF(TRIM(director), ''), 'Unknown') AS director,
                    COALESCE(NULLIF(TRIM("cast"), ''), 'Unknown') AS cast_members,
                    COALESCE(NULLIF(TRIM(country), ''), 'Unknown') AS country,
                    TRY_STRPTIME(TRIM(date_added), '%B %d, %Y') AS date_added,
                    release_year,
                    CASE
                        WHEN rating IS NULL THEN 'Not Rated'
                        WHEN TRIM(rating) = '' THEN 'Not Rated'
                        WHEN rating LIKE '% min' THEN 'Not Rated'
                        ELSE TRIM(rating)
                    END AS rating,
                    CASE
                        WHEN rating LIKE '% min' THEN TRIM(rating)
                        ELSE TRIM(duration)
                    END AS duration_text,
                    TRIM(description) AS description
                FROM '{RAW_PARQUET}'
            )
            SELECT
                show_id,
                type,
                title,
                director,
                cast_members,
                country,
                CAST(date_added AS DATE) AS date_added,
                YEAR(date_added) AS year_added,
                MONTH(date_added) AS month_added,
                release_year,
                rating,
                CASE
                    WHEN rating IN ('TV-Y', 'TV-Y7', 'TV-Y7-FV', 'TV-G', 'G') THEN 'Kids'
                    WHEN rating IN ('TV-PG', 'PG') THEN 'Older Kids'
                    WHEN rating IN ('TV-14', 'PG-13') THEN 'Teens'
                    WHEN rating IN ('TV-MA', 'R', 'NC-17') THEN 'Adults'
                    ELSE 'Not Rated'
                END AS rating_group,
                duration_text,
                CAST(SPLIT_PART(duration_text, ' ', 1) AS INTEGER) AS duration_value,
                CASE
                    WHEN duration_text LIKE '%min' THEN 'min'
                    ELSE 'seasons'
                END AS duration_unit,
                description
            FROM step1
        ) TO '{TITLES_PARQUET}' (FORMAT PARQUET)
    """)

    # ---------- genres table ----------
    # listed_in looks like "Dramas, International Movies" so we split it by comma
    con.execute(f"""
        COPY (
            SELECT DISTINCT show_id, TRIM(genre) AS genre
            FROM (
                SELECT TRIM(show_id) AS show_id,
                       UNNEST(STRING_SPLIT(listed_in, ',')) AS genre
                FROM '{RAW_PARQUET}'
            )
            WHERE TRIM(genre) <> ''
        ) TO '{GENRES_PARQUET}' (FORMAT PARQUET)
    """)

    # ---------- countries table ----------
    # same idea, a title can have many countries. Empty country = 'Unknown'
    con.execute(f"""
        COPY (
            SELECT DISTINCT show_id, TRIM(one_country) AS country
            FROM (
                SELECT TRIM(show_id) AS show_id,
                       UNNEST(STRING_SPLIT(COALESCE(NULLIF(TRIM(country), ''), 'Unknown'), ',')) AS one_country
                FROM '{RAW_PARQUET}'
            )
            WHERE TRIM(one_country) <> ''
        ) TO '{COUNTRIES_PARQUET}' (FORMAT PARQUET)
    """)

    titles = con.execute(f"SELECT COUNT(*) FROM '{TITLES_PARQUET}'").fetchone()[0]
    genres = con.execute(f"SELECT COUNT(*) FROM '{GENRES_PARQUET}'").fetchone()[0]
    countries = con.execute(f"SELECT COUNT(*) FROM '{COUNTRIES_PARQUET}'").fetchone()[0]
    print(f"Transform done: {titles} titles, {genres} genre rows, {countries} country rows")
    con.close()


if __name__ == "__main__":
    transform()
