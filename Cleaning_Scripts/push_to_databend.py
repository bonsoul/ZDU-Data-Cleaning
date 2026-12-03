"""Load the cleaned cholera CSV into Databend as a replaceable snapshot."""

import argparse
import os
import re
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = PROJECT_ROOT / "Cleaned_Dataset" / "cleaned_cholera_data.csv"
DEFAULT_TABLE = "cholera_cases"

COLUMNS = [
    "County",
    "Sub County",
    "Ward",
    "Village/town",
    "Age",
    "Sex",
    "Year",
    "Dates of Onset",
    "Date seen at Health Facility",
    "Outcome (A/D)",
]
TABLE_SCHEMA = {
    "county": "VARCHAR",
    "sub_county": "VARCHAR",
    "ward": "VARCHAR",
    "village_town": "VARCHAR",
    "age": "DOUBLE",
    "sex": "VARCHAR",
    "year": "INT",
    "dates_of_onset": "DATE",
    "date_seen_at_health_facility": "DATE",
    "outcome_a_d": "VARCHAR",
}
BATCH_SIZE = 500


def sanitize_identifier(value):
    identifier = re.sub(r"[^0-9a-zA-Z_]+", "_", str(value).strip())
    identifier = re.sub(r"_+", "_", identifier).strip("_").lower()
    if not identifier:
        raise ValueError(f"Invalid empty SQL identifier from {value!r}")
    return identifier


def _python_value(column, value):
    if pd.isna(value):
        return None
    if column == "age":
        return float(value)
    if column == "year":
        return int(value)
    if column in {"dates_of_onset", "date_seen_at_health_facility"}:
        return pd.to_datetime(value, errors="raise").date()
    return str(value)


def _insert_batches(cursor, table_name, column_names, frame):
    column_sql = ", ".join(f"`{column}`" for column in column_names)
    row_placeholders = "(" + ", ".join("?" for _ in column_names) + ")"

    for start in range(0, len(frame), BATCH_SIZE):
        batch = frame.iloc[start : start + BATCH_SIZE]
        placeholders = ", ".join(row_placeholders for _ in range(len(batch)))
        parameters = [
            _python_value(column, value)
            for row in batch.itertuples(index=False, name=None)
            for column, value in zip(column_names, row)
        ]
        cursor.execute(
            f"INSERT INTO `{table_name}` ({column_sql}) VALUES {placeholders}",
            tuple(parameters),
        )


def load_csv(csv_path=DEFAULT_CSV, table_name=DEFAULT_TABLE, dsn=None):
    csv_path = Path(csv_path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"Cleaned CSV not found: {csv_path}")

    dsn = dsn or os.environ.get("DATABEND_DSN")
    if not dsn:
        raise ValueError("Set DATABEND_DSN to the Databend connection string.")

    table_name = sanitize_identifier(table_name)
    staging_table = sanitize_identifier(f"{table_name}_staging")
    frame = pd.read_csv(csv_path)
    missing_columns = [column for column in COLUMNS if column not in frame.columns]
    if missing_columns:
        raise ValueError(f"Cleaned CSV is missing required columns: {', '.join(missing_columns)}")
    if frame.empty:
        raise ValueError(f"Cleaned CSV contains no records: {csv_path}")

    frame = frame[COLUMNS]
    target_columns = [sanitize_identifier(column) for column in COLUMNS]
    schema_sql = ", ".join(
        f"`{column}` {TABLE_SCHEMA[column]}" for column in target_columns
    )

    from databend_driver import BlockingDatabendClient

    client = BlockingDatabendClient(dsn)
    cursor = client.cursor()
    try:
        cursor.execute(f"DROP TABLE IF EXISTS `{staging_table}`")
        cursor.execute(f"CREATE TABLE `{staging_table}` ({schema_sql})")
        _insert_batches(cursor, staging_table, target_columns, frame)
        cursor.execute(
            f"CREATE OR REPLACE TABLE `{table_name}` AS "
            f"SELECT * FROM `{staging_table}`"
        )
        cursor.execute(f"DROP TABLE `{staging_table}`")
    finally:
        cursor.close()

    print(f"Loaded {len(frame):,} records into Databend table {table_name}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--table", default=DEFAULT_TABLE)
    args = parser.parse_args()
    load_csv(args.csv, args.table)
