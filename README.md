# Netflix ETL Pipeline and Streamlit Dashboard

Final Project: Complete ETL Pipeline

Members: Rynzo Raphael Ruiz and Johann Lloyd Megalbio

## 1. What our project is about

For this project we made a complete ETL pipeline (Extract, Transform, Load) using a Netflix dataset, then built a Streamlit dashboard on top of the cleaned data.

The two rules from our teacher were followed:
- We did not use pandas in our code. All the data work is done with raw SQL queries using DuckDB.
- The dashboard is made with Streamlit.

Streamlit installs pandas by itself because it needs it inside its own code, but we never import or use pandas in any of our files.

## 2. The dataset

We used the **Netflix Movies and TV Shows** dataset from Kaggle (https://www.kaggle.com/datasets/shivamb/netflix-shows). The file is `netflix_titles.csv`.

- 8,807 rows and 12 columns
- 6,131 movies and 2,676 TV shows
- Columns: show_id, type, title, director, cast, country, date_added, release_year, rating, duration, listed_in, description
- Release years go from 1925 to 2021, and the titles were added to Netflix from 2008 to September 2021

### Problems we found in the raw data

| Problem | How many rows |
|---|---|
| director is empty | 2,634 |
| cast is empty | 825 |
| country is empty | 831 |
| date_added is empty | 10 |
| rating is empty | 4 |
| duration is empty (the duration was typed inside the rating column instead) | 3 |
| date_added has an extra space at the start | 88 |
| one cell can hold many values (country, listed_in) | many |

## 3. How the pipeline works

### Extract (extract.py)
We read the csv with DuckDB's `read_csv` and save it as `raw_netflix.parquet`. We change nothing here. This way we always keep a raw copy of the data.

### Transform (transform.py)
This is where the cleaning happens. Everything is done in SQL.

1. `TRIM` removes the extra spaces in the text columns.
2. Empty director, cast and country values become `'Unknown'`.
3. `date_added` was text like "September 25, 2021", so we changed it into a real DATE using `TRY_STRPTIME`. From it we also made `year_added` and `month_added`.
4. Three rows (the Louis C.K. titles) had their duration written in the rating column. We moved it to the duration column and set their rating to `'Not Rated'`.
5. The 4 empty ratings also became `'Not Rated'`.
6. `duration` was text like "90 min" or "2 Seasons". We split it into a number (`duration_value`) and a unit (`duration_unit`, either `min` or `seasons`).
7. We made a new column `rating_group` (Kids, Older Kids, Teens, Adults, Not Rated). This grouping is our own, so it is easier to chart than 14 different ratings:
   - Kids: TV-Y, TV-Y7, TV-Y7-FV, TV-G, G
   - Older Kids: TV-PG, PG
   - Teens: TV-14, PG-13
   - Adults: TV-MA, R, NC-17
   - Not Rated: NR, UR, and the empty ones
8. The columns `country` and `listed_in` can hold many values in one cell (for example "United States, India"). We used `STRING_SPLIT` and `UNNEST` to put them in two separate tables, `title_countries` and `title_genres`, with one value per row. The result is 10,843 country rows and 19,323 genre rows.

### Load (load.py)
We load the 3 clean parquet files into a DuckDB database file called `netflix.duckdb`. The tables are:

- `titles` (8,807 rows, one per movie or TV show)
- `title_genres` (19,323 rows)
- `title_countries` (10,843 rows)

After loading, the script runs some checks: the number of rows, if every show_id is unique, if any title is missing, and if every title has at least one genre and one country. All checks pass.

## 4. The dashboard (app.py and queries.py)

All the SQL is in `queries.py`. `app.py` only shows the results.

Filters on the left side: type (Movie / TV Show), rating group, and a release year range.

What the dashboard shows:
- Total titles, number of movies, number of TV shows, and the average movie length
- Movies vs TV shows (bar chart)
- Titles added to Netflix per year (line chart, movies and TV shows separately)
- Top 10 countries (bar chart)
- Top 10 genres (bar chart)
- Titles by rating group (bar chart)
- Top 10 directors (table)
- A search box to look for a title

All the charts and numbers change when the filters are changed.

SQL things we used: `SELECT`, `WHERE`, `GROUP BY`, `ORDER BY`, `LIMIT`, `JOIN`, `COUNT`, `SUM`, `AVG`, `CASE WHEN`, `COALESCE`, `ILIKE`, and `?` parameters so the filter values go into the query safely.

## 5. How to run it

1. Install Python 3 and then the packages:
   ```
   pip install -r requirements.txt
   ```
2. Run the pipeline (this makes the parquet files and the database):
   ```
   python run_pipeline.py
   ```
3. Start the dashboard:
   ```
   streamlit run app.py
   ```
   It opens in the browser, usually at http://localhost:8501

The pipeline can be run again anytime. It replaces the old tables, so nothing gets duplicated.

## 6. How we checked our work

To make sure the numbers are right, we compared the pipeline and the dashboard results with a separate count done in plain Python on the original csv file. These matched: the number of rows (8,807), genre rows (19,323), country rows (10,843), titles added per year, the top 10 countries, the top 10 genres, the average movie length (99.6 min), and the top directors.

## 7. Limitations

- The dataset only goes up to September 2021, so newer Netflix titles are not in it.
- Some titles have more than one country or genre, so in the country and genre charts one title is counted once for each of them. The bars will not add up to the total number of titles.
- The director column can hold more than one name in one cell (for example "Raúl Campos, Jan Suter"). In the Top 10 directors table we count the whole cell as one value, we did not split it.
- 'Unknown' director, cast and country mean the information was not in the data. About 30% of the directors are unknown.
- The `rating_group` is our own grouping and is not an official Netflix category.
