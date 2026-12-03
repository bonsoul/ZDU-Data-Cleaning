from pathlib import Path

import pandas as pd
import streamlit as st


DATA_PATH = (
    Path(__file__).resolve().parent.parent
    / "Cleaned_Dataset"
    / "cleaned_cholera_data.csv"
)


@st.cache_data
def load_data():
    if not DATA_PATH.is_file():
        raise FileNotFoundError(
            "Cleaned dataset not found. Expected it at "
            f"{DATA_PATH}."
        )

    data = pd.read_csv(DATA_PATH)
    data["Year"] = pd.to_numeric(data["Year"], errors="coerce").astype("Int64")
    data["Age"] = pd.to_numeric(data["Age"], errors="coerce")
    data["County"] = data["County"].astype("string").str.strip().str.title()
    return data


st.set_page_config(page_title="Cholera data dashboard", page_icon="📊", layout="wide")
st.title("Cholera cases dashboard")
st.caption(
    "Explore the cleaned, deidentified cholera line list. "
    "Counts reflect records in the dataset, not population-adjusted rates."
)

data = load_data()

with st.sidebar:
    st.header("Filters")
    years = sorted(data["Year"].dropna().unique().tolist())
    counties = sorted(data["County"].dropna().unique().tolist())
    sexes = sorted(data["Sex"].dropna().astype(str).unique().tolist())
    outcomes = sorted(data["Outcome (A/D)"].dropna().astype(str).unique().tolist())

    selected_years = st.multiselect("Year", years, default=years)
    selected_counties = st.multiselect("County", counties, default=counties)
    selected_sexes = st.multiselect("Sex", sexes, default=sexes)
    selected_outcomes = st.multiselect(
        "Outcome", outcomes, default=outcomes
    )

filtered = data[
    data["Year"].isin(selected_years)
    & data["County"].isin(selected_counties)
    & data["Sex"].astype(str).isin(selected_sexes)
    & data["Outcome (A/D)"].astype(str).isin(selected_outcomes)
]

record_count = len(filtered)
death_count = int(filtered["Outcome (A/D)"].eq("D").sum())
known_sex = filtered["Sex"].isin(["M", "F"]).sum()
female_share = (
    filtered["Sex"].eq("F").sum() / known_sex * 100 if known_sex else 0
)
median_age = filtered["Age"].median()

metric_columns = st.columns(4)
metric_columns[0].metric("Records", f"{record_count:,}")
metric_columns[1].metric(
    "Deaths recorded",
    f"{death_count:,}",
    f"{death_count / record_count:.1%} of records" if record_count else "0%",
)
metric_columns[2].metric(
    "Median age",
    f"{median_age:.0f} years" if pd.notna(median_age) else "N/A",
)
metric_columns[3].metric(
    "Female share",
    f"{female_share:.1f}%" if known_sex else "N/A",
    "among records marked M or F",
)

if filtered.empty:
    st.info("No records match the selected filters.")
else:
    left, right = st.columns(2)

    with left:
        st.subheader("Records by year")
        yearly = (
            filtered.dropna(subset=["Year"])
            .groupby("Year")
            .size()
            .rename("Records")
            .sort_index()
        )
        st.line_chart(yearly)

        st.subheader("Age distribution")
        age_data = filtered["Age"].dropna()
        if age_data.empty:
            st.info("No age values are available for this selection.")
        else:
            age_bins = pd.cut(age_data, bins=range(0, 121, 10), right=False)
            age_counts = age_bins.value_counts(sort=False)
            age_counts.index = [
                f"{interval.left}-{interval.right - 1}"
                for interval in age_counts.index
            ]
            st.bar_chart(age_counts.rename("Records"))

    with right:
        st.subheader("Top counties")
        county_counts = (
            filtered["County"]
            .value_counts()
            .head(10)
            .sort_values()
        )
        st.bar_chart(county_counts.rename("Records"))

        st.subheader("Recorded outcomes")
        outcome_counts = filtered["Outcome (A/D)"].value_counts().sort_values()
        st.bar_chart(outcome_counts.rename("Records"))

    with st.expander("View filtered records"):
        st.dataframe(filtered, use_container_width=True, hide_index=True)
