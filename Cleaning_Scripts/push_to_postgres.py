import os
import re

import pandas as pd
import psycopg2
from psycopg2 import sql


# ============================================================
# PostgreSQL connection
# ============================================================

DB_HOST = "localhost"
DB_NAME = "Chorela_Database(08-23)"
DB_USER = "postgres"
DB_PASSWORD = "1234"       # Empty password
DB_PORT = 5432

TABLE_NAME = "cholera_cases"


# ============================================================
# Project paths
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

CSV_PATH = os.path.join(
    BASE_DIR,
    "Cleaned_Dataset",
    "cleaned_cholera_data.csv"
)


# ============================================================
# Clean column names
# ============================================================

def sanitize_column_name(column_name):
    """Convert DataFrame column names to safe PostgreSQL identifiers."""

    name = str(column_name).strip()

    # Replace special characters with _
    name = re.sub(r"[^0-9a-zA-Z_]+", "_", name)

    # Remove repeated underscores
    name = re.sub(r"_+", "_", name)

    # Remove underscores at beginning/end
    name = name.strip("_")

    # PostgreSQL convention: lowercase
    name = name.lower()

    return name or "column"


# ============================================================
# Upload CSV to PostgreSQL
# ============================================================

def upload_csv_to_postgres(csv_path, table_name=TABLE_NAME):

    # Check CSV exists
    if not os.path.exists(csv_path):
        raise FileNotFoundError(
            f"CSV file was not found:\n{csv_path}"
        )

    print(f"Reading CSV:\n{csv_path}")

    # Read CSV
    df = pd.read_csv(csv_path)

    # Check empty dataset
    if df.empty:
        raise ValueError(
            f"The CSV file is empty:\n{csv_path}"
        )

    # Clean column names
    df.columns = [
        sanitize_column_name(col)
        for col in df.columns
    ]

    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")

    # ========================================================
    # Connect to PostgreSQL
    # ========================================================

    print("Connecting to PostgreSQL...")

    conn = psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT
    )

    print("Connected successfully!")

    cur = conn.cursor()

    try:

        # ====================================================
        # Create table
        # ====================================================

        columns_sql = ", ".join(
            f'"{col}" TEXT'
            for col in df.columns
        )

        create_table_sql = f"""
            DROP TABLE IF EXISTS "{table_name}";

            CREATE TABLE "{table_name}" (
                {columns_sql}
            );
        """

        print(f"Creating table '{table_name}'...")

        cur.execute(create_table_sql)

        # ====================================================
        # Create temporary CSV
        # ====================================================

        temp_csv = os.path.join(
            BASE_DIR,
            "temp_postgres_upload.csv"
        )

        df.to_csv(
            temp_csv,
            index=False,
            na_rep="NULL"
        )

        # ====================================================
        # COPY CSV into PostgreSQL
        # ====================================================

        column_list = ", ".join(
            f'"{col}"'
            for col in df.columns
        )

        copy_sql = f"""
            COPY "{table_name}" ({column_list})
            FROM STDIN
            WITH CSV HEADER
            NULL 'NULL';
        """

        print("Uploading data...")

        with open(
            temp_csv,
            "r",
            encoding="utf-8"
        ) as f:

            cur.copy_expert(
                copy_sql,
                f
            )

        # ====================================================
        # Commit transaction
        # ====================================================

        conn.commit()

        print(
            f"\nSuccessfully uploaded "
            f"{len(df):,} rows to PostgreSQL."
        )

        print(
            f"Table: {table_name}"
        )

    except Exception:

        # Rollback if anything fails
        conn.rollback()

        raise

    finally:

        cur.close()
        conn.close()

        # Remove temporary CSV
        if os.path.exists(temp_csv):
            os.remove(temp_csv)


# ============================================================
# Run script
# ============================================================

if __name__ == "__main__":

    try:

        upload_csv_to_postgres(CSV_PATH)

    except Exception as exc:

        print(f"\nUpload failed: {exc}")

        raise