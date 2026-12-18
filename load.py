# load.py
# Step 3 of the pipeline: LOAD
# We load the clean parquet files into a DuckDB database file (netflix.duckdb).
# The Streamlit dashboard reads from this database.
# After loading we also run a few simple checks.

import os
import duckdb

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "data", "netflix.duckdb")
TITLES_PARQUET = os.path.join(BASE_DIR, "data", "clean_titles.parquet")
GENRES_PARQUET = os.path.join(BASE_DIR, "data", "clean_genres.parquet")
COUNTRIES_PARQUET = os.path.join(BASE_DIR, "data", "clean_countries.parquet")


def load():
    con = duckdb.connect(DB_FILE)

    # CREATE OR REPLACE so we can run the pipeline again without errors
    con.execute(f"CREATE OR REPLACE TABLE titles AS SELECT * FROM '{TITLES_PARQUET}'")
    con.execute(f"CREATE OR REPLACE TABLE title_genres AS SELECT * FROM '{GENRES_PARQUET}'")
    con.execute(f"CREATE OR REPLACE TABLE title_countries AS SELECT * FROM '{COUNTRIES_PARQUET}'")

    # ---------- simple checks ----------
    total = con.execute("SELECT COUNT(*) FROM titles").fetchone()[0]
    unique_ids = con.execute("SELECT COUNT(DISTINCT show_id) FROM titles").fetchone()[0]
    null_titles = con.execute("SELECT COUNT(*) FROM titles WHERE title IS NULL").fetchone()[0]
    no_genre = con.execute("""
        SELECT COUNT(*) FROM titles
        WHERE show_id NOT IN (SELECT show_id FROM title_genres)
    """).fetchone()[0]
    no_country = con.execute("""
        SELECT COUNT(*) FROM titles
        WHERE show_id NOT IN (SELECT show_id FROM title_countries)
    """).fetchone()[0]

    print("Load done. Checking the tables...")
    print(f"  titles rows: {total}")
    print(f"  unique show_id: {unique_ids}")
    print(f"  titles with no title: {null_titles}")
    print(f"  titles with no genre: {no_genre}")
    print(f"  titles with no country: {no_country}")

    if total != unique_ids or null_titles > 0 or no_genre > 0 or no_country > 0:
        print("  WARNING: something is wrong with the data, please check")
    else:
        print("  All checks passed")

    con.close()


if __name__ == "__main__":
    load()
