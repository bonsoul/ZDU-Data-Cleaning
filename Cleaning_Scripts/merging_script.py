"""
Merge MERGED_LINELIST_2008-2023_deidentified.xlsx
==================================================
Each yearly sheet uses a different column layout. This script maps every
sheet onto one common target schema (the schema already used by the
'2008-2012' / 'MERGED DATA' sheets) and stacks everything into one table.

TARGET SCHEMA
    County, Sub County, Ward, Village/town, Age, Sex, Year,
    Dates of Onset, Date seen at Health Facility, Name of Health Facility,
    Specimen type, Specimen date, Cholera lab result, Outcome (A/D)

Run:  python3 merge_linelist.py
"""

from pathlib import Path

import pandas as pd
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "Raw_Dataset" / "MERGED LINELIST 2008-2023_deidentified.xlsx"
OUT = PROJECT_ROOT / "Cleaned_Dataset" / "MERGED_LINELIST_2008-2023_standardized.xlsx"

TARGET_COLS = [
    "County", "Sub County", "Ward", "Village/town", "Age", "Sex", "Year",
    "Dates of Onset", "Date seen at Health Facility", "Name of Health Facility",
    "Specimen type", "Specimen date", "Cholera lab result", "Outcome (A/D)",
    "source_sheet",  # traceability column, drop later if you don't want it
]


def blank_target(n):
    return pd.DataFrame({c: [np.nan] * n for c in TARGET_COLS})


def normalize_sex(s):
    if pd.isna(s):
        return np.nan
    s = str(s).strip().lower()
    if s.startswith("m"):
        return "M"
    if s.startswith("f"):
        return "F"
    return np.nan


def normalize_outcome(s):
    if pd.isna(s):
        return np.nan
    s = str(s).strip().lower()
    if s.startswith("a") or "alive" in s or "discharg" in s:
        return "A"
    if s.startswith("d") or "dead" in s or "death" in s:
        return "D"
    return s.upper()[:1]


def combine_first_notna(*series_list):
    """Row-wise coalesce: first non-null value across the given series."""
    out = series_list[0].copy()
    for s in series_list[1:]:
        out = out.where(out.notna(), s)
    return out


# ---------------------------------------------------------------------------
# 1) 2008-2012  -- already in target schema, just copy straight across
# ---------------------------------------------------------------------------
def load_2008_2012():
    df = pd.read_excel(SRC, sheet_name="2008-2012")
    out = blank_target(len(df))
    for c in TARGET_COLS[:-1]:
        if c in df.columns:
            out[c] = df[c]
    out["source_sheet"] = "2008-2012"
    return out


# ---------------------------------------------------------------------------
# 2) 2012
# ---------------------------------------------------------------------------
def load_2012():
    df = pd.read_excel(SRC, sheet_name="2012")
    out = blank_target(len(df))
    out["County"] = df["COUNTY"]
    out["Sub County"] = df["SUBCOUNTY"]
    out["Ward"] = df["WARD"]
    out["Village/town"] = df["RESIDENCE"]
    out["Age"] = df["AGE"]
    out["Sex"] = df["SEX"].apply(normalize_sex)
    out["Date seen at Health Facility"] = pd.to_datetime(df["DATEfirstSEEN"], errors="coerce", dayfirst=True)
    out["Dates of Onset"] = pd.to_datetime(df["DATE OF ONSET"], errors="coerce", dayfirst=True)
    out["Name of Health Facility"] = df["HEALTH FACILITY"]
    out["Cholera lab result"] = combine_first_notna(df["RDT RESULT(POS/NEG)"], df["CULTURE RESULT(POS/NEG)"])
    out["Outcome (A/D)"] = df["OUTCOME"].apply(normalize_outcome) if "OUTCOME" in df.columns else np.nan
    out["Year"] = out["Dates of Onset"].dt.year.fillna(out["Date seen at Health Facility"].dt.year)
    out["Year"] = out["Year"].fillna(2012)
    out["source_sheet"] = "2012"
    return out


# ---------------------------------------------------------------------------
# 3) 2013
# ---------------------------------------------------------------------------
def load_2013():
    df = pd.read_excel(SRC, sheet_name="2013")
    out = blank_target(len(df))
    out["County"] = df["COUNTY"]
    out["Sub County"] = df["SUBCOUNTY"]
    out["Ward"] = df["WARD"]
    out["Village/town"] = df["RESIDENCE"]
    out["Age"] = df["AGE"]  # NB: mixed formats like '7M','1Y' -- left as-is, see note
    out["Sex"] = df["SEX"].apply(normalize_sex)
    out["Date seen at Health Facility"] = pd.to_datetime(
        df["DATEfirstSEEN"].astype(str).str.replace("|", "/", regex=False), errors="coerce", dayfirst=True
    )
    out["Dates of Onset"] = pd.to_datetime(
        df["DATE OF ONSET"].astype(str).str.replace("|", "/", regex=False), errors="coerce", dayfirst=True
    )
    out["Cholera lab result"] = combine_first_notna(df["RDT RESULT(POS/NEG)"], df["CULTURE RESULT(POS/NEG)"])
    out["Outcome (A/D)"] = df["OUTCOME"].apply(normalize_outcome) if "OUTCOME" in df.columns else np.nan
    out["Year"] = out["Dates of Onset"].dt.year.fillna(out["Date seen at Health Facility"].dt.year).fillna(2013)
    out["source_sheet"] = "2013"
    return out


# ---------------------------------------------------------------------------
# 4) 2015-2017  (sheet name has a leading space: " 2015-2017")
# ---------------------------------------------------------------------------
def load_2015_2017():
    df = pd.read_excel(SRC, sheet_name=" 2015-2017")
    out = blank_target(len(df))
    out["County"] = df["COUNTY"]
    out["Sub County"] = df["SUB-COUNTY"]
    out["Ward"] = df["WARD"]
    out["Village/town"] = df["VILLAGE"]
    out["Age"] = df["AGE"]
    out["Sex"] = df["SEX"].apply(normalize_sex)
    out["Name of Health Facility"] = df["Health facility"]
    out["Date seen at Health Facility"] = pd.to_datetime(df["Date to FACILITY "], errors="coerce", dayfirst=True)
    out["Dates of Onset"] = pd.to_datetime(df["Date of onset"], errors="coerce", dayfirst=True)
    out["Cholera lab result"] = combine_first_notna(df["RDT RESULT"], df["CULTURE RESULT"])
    out["Outcome (A/D)"] = df["OUTCOME"].apply(normalize_outcome) if "OUTCOME" in df.columns else np.nan
    out["Year"] = df["YEAR"] if "YEAR" in df.columns else out["Dates of Onset"].dt.year
    out["source_sheet"] = "2015-2017"
    return out


# ---------------------------------------------------------------------------
# 5) 2018
# ---------------------------------------------------------------------------
def load_2018():
    df = pd.read_excel(SRC, sheet_name="2018")
    out = blank_target(len(df))
    out["County"] = df["County"]
    out["Sub County"] = df["Sub-County"]
    out["Ward"] = df["Ward"]
    out["Village/town"] = combine_first_notna(df["Village"], df["Location"], df["Sub Location"])
    out["Age"] = df["Age*\n()"]
    out["Sex"] = df["sex"].apply(normalize_sex)
    out["Name of Health Facility"] = df["Health facility"]
    out["Date seen at Health Facility"] = pd.to_datetime(df["Date seen at facility"], errors="coerce", dayfirst=True)
    out["Dates of Onset"] = pd.to_datetime(df["Date of onset of illness"], errors="coerce", dayfirst=True)
    out["Specimen type"] = df["Type"] if "Type" in df.columns else np.nan
    out["Cholera lab result"] = combine_first_notna(df["RDT"], df["Culture"])
    out["Outcome (A/D)"] = combine_first_notna(
        df["Alive"].apply(lambda x: "A" if pd.notna(x) else np.nan),
        df["Dead"].apply(lambda x: "D" if pd.notna(x) else np.nan),
        df["Discharge(D),Admitted(A)"].apply(normalize_outcome),
    )
    out["Year"] = df["Year"] if "Year" in df.columns else out["Dates of Onset"].dt.year
    out["source_sheet"] = "2018"
    return out


# ---------------------------------------------------------------------------
# 6) 2019
# ---------------------------------------------------------------------------
def load_2019():
    df = pd.read_excel(SRC, sheet_name="2019")
    out = blank_target(len(df))
    out["County"] = df["County"]
    out["Sub County"] = df["Sub-County"]
    out["Ward"] = df["Ward"]
    out["Village/town"] = combine_first_notna(df["Village"], df["Location"], df["Sub Location"])
    out["Age"] = df["Age*\n()"]
    out["Sex"] = df["sex"].apply(normalize_sex)
    out["Name of Health Facility"] = df["Health facility"]
    out["Date seen at Health Facility"] = pd.to_datetime(df["Date seen at facility"], errors="coerce", dayfirst=True)
    out["Dates of Onset"] = pd.to_datetime(df["Date of onset of illness"], errors="coerce", dayfirst=True)
    out["Specimen date"] = pd.to_datetime(df["date test done"], errors="coerce", dayfirst=True) if "date test done" in df.columns else np.nan
    out["Specimen type"] = df["Type"] if "Type" in df.columns else np.nan
    out["Cholera lab result"] = combine_first_notna(df["RDT"], df["Culture"])
    out["Outcome (A/D)"] = combine_first_notna(
        df["Alive"].apply(lambda x: "A" if pd.notna(x) else np.nan),
        df["Dead"].apply(lambda x: "D" if pd.notna(x) else np.nan),
        df["Discharge(D),Admitted(A)"].apply(normalize_outcome),
    )
    out["Year"] = out["Dates of Onset"].dt.year
    out["source_sheet"] = "2019"
    return out


# ---------------------------------------------------------------------------
# 7) 2020   (sheet name has a trailing space: "2020 ")
# ---------------------------------------------------------------------------
def load_2020():
    df = pd.read_excel(SRC, sheet_name="2020 ")
    out = blank_target(len(df))
    out["County"] = df["COUNTY"]
    out["Sub County"] = df["SUB COUNTY"]
    out["Ward"] = df["WARD"]
    out["Village/town"] = df["VILLAGE/TOWN AND NEIGHBORHOOD"]
    out["Age"] = df["AGE"]
    out["Sex"] = df["SEX"].apply(normalize_sex)
    out["Name of Health Facility"] = df["HEALTH FACILITY"]
    out["Date seen at Health Facility"] = pd.to_datetime(df["DATE SEEN AT HEALTH FACILITY"], errors="coerce", dayfirst=True)
    out["Dates of Onset"] = pd.to_datetime(df["DATE OF ONSET OF DISEASES"], errors="coerce", dayfirst=True)
    out["Specimen date"] = pd.to_datetime(df["LAB TESTS Date"], errors="coerce", dayfirst=True) if "LAB TESTS Date" in df.columns else np.nan
    out["Specimen type"] = df["LAB TESTS Type"] if "LAB TESTS Type" in df.columns else np.nan
    out["Cholera lab result"] = combine_first_notna(df["Lab Results Culture"], df["Lab Results -RDT"])
    out["Outcome (A/D)"] = df["Outcome"].apply(normalize_outcome) if "Outcome" in df.columns else np.nan
    out["Year"] = out["Dates of Onset"].dt.year
    out["source_sheet"] = "2020"
    return out


# ---------------------------------------------------------------------------
# 8) 2021
# ---------------------------------------------------------------------------
def load_2021():
    df = pd.read_excel(SRC, sheet_name="2021")
    out = blank_target(len(df))
    out["County"] = df["County"]
    out["Sub County"] = df["Sub county"]
    out["Ward"] = df["Camp"] if "Camp" in df.columns else np.nan
    out["Village/town"] = df["Villages or Towns and neighbourhood"]
    out["Age"] = df["Age*\n(yrs)"]
    out["Sex"] = df["Sex"].apply(normalize_sex)
    out["Date seen at Health Facility"] = pd.to_datetime(df["Date seen at facility"], errors="coerce", dayfirst=True)
    out["Dates of Onset"] = pd.to_datetime(df["Date of onset of illness"], errors="coerce", dayfirst=True)
    out["Specimen date"] = pd.to_datetime(df["Date of sample collection"], errors="coerce", dayfirst=True) if "Date of sample collection" in df.columns else np.nan
    out["Specimen type"] = df["type"] if "type" in df.columns else np.nan
    out["Cholera lab result"] = combine_first_notna(df["Culture Results"], df["Rapid Test (RT) Results"])
    out["Outcome (A/D)"] = combine_first_notna(
        df["Alive"].apply(lambda x: "A" if pd.notna(x) else np.nan),
        df["Dead"].apply(lambda x: "D" if pd.notna(x) else np.nan),
    )
    out["Year"] = out["Dates of Onset"].dt.year
    out["source_sheet"] = "2021"
    return out


# ---------------------------------------------------------------------------
# 9) 2022-2023  ** UNRELIABLE HEADERS **
# ---------------------------------------------------------------------------
# The header row in this sheet is corrupted: most columns are literally
# labelled "ID NO" regardless of what they contain. The mapping below is a
# BEST-EFFORT reconstruction made by inspecting the first few data rows
# positionally, not from the (broken) header text. Columns 3-7 and 10-12
# have correct headers; everything else was inferred from sample values
# and MUST be verified against the original data collectors / a codebook
# before this sheet is trusted for analysis.
#
# Inferred layout (0-indexed):
#   0 serial no.        8  Sex             20 Culture result   26 Discharge status
#   1 (blank)            9  Age             21 Serotype         29 Comments
#   2 unclear flag      10 Date seen       23 Alive/Dead flag  31 Age (duplicate)
#   3 County            11 Date of onset   16 RDT done (Y/N)
#   4 Sub County        12 EPI week        17 RDT result
#   5 Ward              13 unclear (0/1)   19 Culture done (Y/N)
#   6 Village
#   7 Hospital
# ---------------------------------------------------------------------------
def load_2022_2023():
    df = pd.read_excel(SRC, sheet_name="2022-2023", header=None, skiprows=1)
    out = blank_target(len(df))
    out["County"] = df[3]
    out["Sub County"] = df[4]
    out["Ward"] = df[5]
    out["Village/town"] = df[6]
    out["Name of Health Facility"] = df[7]
    out["Sex"] = df[8].apply(normalize_sex)
    out["Age"] = df[9]
    out["Date seen at Health Facility"] = pd.to_datetime(df[10], errors="coerce", dayfirst=True)
    out["Dates of Onset"] = pd.to_datetime(df[11], errors="coerce", dayfirst=True)
    out["Cholera lab result"] = combine_first_notna(df[17], df[20])  # RDT result / Culture result
    out["Outcome (A/D)"] = df[23].apply(normalize_outcome)  # Alive/Dead
    out["Year"] = out["Dates of Onset"].dt.year
    out["source_sheet"] = "2022-2023 (UNVERIFIED mapping)"
    return out


# ---------------------------------------------------------------------------
# Run everything
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)

    loaders = [
        load_2008_2012, load_2012, load_2013, load_2015_2017,
        load_2018, load_2019, load_2020, load_2021, load_2022_2023,
    ]

    pieces = []
    for fn in loaders:
        piece = fn()
        print(f"{fn.__name__:20s} -> {len(piece):5d} rows")
        pieces.append(piece)

    merged = pd.concat(pieces, ignore_index=True)

    # Light standardization
    merged["Age"] = pd.to_numeric(merged["Age"], errors="coerce")  # drops odd values like '7M'/'1Y' to NaN
    merged["Year"] = pd.to_numeric(merged["Year"], errors="coerce").astype("Int64")

    print(f"\nTOTAL merged rows: {len(merged)}")
    merged.to_excel(OUT, index=False, sheet_name="MERGED DATA")
    print(f"Written to {OUT}")