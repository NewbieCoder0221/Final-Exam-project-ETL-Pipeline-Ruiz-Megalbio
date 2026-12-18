# run_pipeline.py
# Runs the whole ETL pipeline in order: extract -> transform -> load
# Usage: python run_pipeline.py

from extract import extract
from transform import transform
from load import load

if __name__ == "__main__":
    print("Starting the Netflix ETL pipeline")
    print("-" * 40)
    extract()
    transform()
    load()
    print("-" * 40)
    print("Pipeline finished. Now you can run: streamlit run app.py")
