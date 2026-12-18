# extract.py
# Step 1 of the pipeline: EXTRACT
# We read the original netflix csv file and save it as a parquet file.
# We do not change anything here, the data stays raw.

import os
import duckdb

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, "data", "netflix_titles.csv")
RAW_PARQUET = os.path.join(BASE_DIR, "data", "raw_netflix.parquet")


def extract():
    con = duckdb.connect()

    # read_csv guesses the column types by itself
    con.execute(f"""
        COPY (
            SELECT * FROM read_csv('{CSV_FILE}', header = true)
        ) TO '{RAW_PARQUET}' (FORMAT PARQUET)
    """)

    total = con.execute(f"SELECT COUNT(*) FROM '{RAW_PARQUET}'").fetchone()[0]
    print(f"Extract done: {total} rows saved to raw_netflix.parquet")
    con.close()


if __name__ == "__main__":
    extract()
