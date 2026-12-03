"""Apply the documented cleaning rules to the standardized cholera linelist."""

import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "Cleaned_Dataset" / "MERGED_LINELIST_2008-2023_standardized.xlsx"
DEFAULT_OUTPUT = PROJECT_ROOT / "Cleaned_Dataset" / "cleaned_cholera_data.csv"

REQUIRED_COLUMNS = [
    "County",
    "Sub County",
    "Sex",
    "Age",
    "Year",
    "Dates of Onset",
    "Date seen at Health Facility",
    "Outcome (A/D)",
    "Ward",
    "Village/town",
]


def clean_dataframe(df):
    """Return records cleaned using the rules documented in the cleaning notebook."""
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing_columns:
        raise ValueError(f"Input is missing required columns: {', '.join(missing_columns)}")

    df = df.drop(
        columns=[
            "Specimen type",
            "Specimen date",
            "Cholera lab result",
            "source_sheet",
            "Name of Health Facility",
        ],
        errors="ignore",
    ).copy()

    df = df.dropna(subset=["County", "Sex", "Age", "Dates of Onset"])
    df["Age"] = pd.to_numeric(df["Age"], errors="coerce")
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df["Dates of Onset"] = pd.to_datetime(df["Dates of Onset"], errors="coerce")
    df["Date seen at Health Facility"] = pd.to_datetime(
        df["Date seen at Health Facility"], errors="coerce"
    )
    df = df.dropna(subset=["Age", "Dates of Onset"])
    df = df[df["Age"].between(0, 120)]

    df["Year"] = df["Year"].fillna(df["Date seen at Health Facility"].dt.year)
    df["Year"] = df["Year"].fillna(df["Dates of Onset"].dt.year)
    df = df.dropna(subset=["Year"])
    df = df[df["Year"].between(2008, 2023)]
    df["Year"] = df["Year"].astype("int64")

    df["Sex"] = df["Sex"].astype(str).str.strip().str.upper().replace(
        {"MALE": "M", "FEMALE": "F", "UNKNOWN": "Unknown"}
    )
    df.loc[~df["Sex"].isin(["M", "F", "Unknown"]), "Sex"] = "Unknown"

    df["Outcome (A/D)"] = df["Outcome (A/D)"].fillna("Unknown").astype(str).str.strip().str.upper()
    df["Outcome (A/D)"] = df["Outcome (A/D)"].replace(
        {
            "ALIVE": "A",
            "DISCHARGED": "A",
            "DIED": "D",
            "DEAD": "D",
            "DEATH": "D",
            "UNKNOWN": "Unknown",
        }
    )
    df.loc[~df["Outcome (A/D)"].isin(["A", "D", "Unknown"]), "Outcome (A/D)"] = "Unknown"
    empty_rows = df.isna().sum(axis=1) > df.shape[1] * 0.5
    df = df.loc[~empty_rows].copy()

    df["Ward"] = df["Ward"].fillna(df["Sub County"]).fillna("Unknown")
    df["Village/town"] = df["Village/town"].fillna("Unknown")
    df["Date seen at Health Facility"] = (
        df["Date seen at Health Facility"]
        .fillna(df["Dates of Onset"])
        .fillna(pd.to_datetime(df["Year"].astype(str) + "-01-01", errors="coerce"))
    )

    if df.empty:
        raise ValueError("Cleaning produced no valid records.")

    return df.reset_index(drop=True)


def clean_file(input_path=DEFAULT_INPUT, output_path=DEFAULT_OUTPUT):
    input_path = Path(input_path)
    output_path = Path(output_path)
    if not input_path.is_file():
        raise FileNotFoundError(f"Standardized workbook not found: {input_path}")

    cleaned = clean_dataframe(pd.read_excel(input_path))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(output_path, index=False, date_format="%Y-%m-%d")
    print(f"Cleaned {len(cleaned):,} records into {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    clean_file(args.input, args.output)
