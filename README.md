# Zoonotic Disease Unit — Data Pipeline

This repository standardizes the deidentified cholera line list (2008–2023), applies the cleaning and validation rules from the notebook, and loads the resulting snapshot into Databend.

## Pipeline

The Airflow DAG runs these tasks in order:

1. `merge_source_workbook` combines the source workbook sheets into `Cleaned_Dataset/MERGED_LINELIST_2008-2023_standardized.xlsx`.
2. `clean_and_validate` applies the documented validation and null-handling rules, then writes `Cleaned_Dataset/cleaned_cholera_data.csv`.
3. `load_databend_snapshot` stages the CSV in Databend and replaces the `cholera_cases` table only after the staging load succeeds.

The DAG is manual-trigger only (`schedule=None`); it does not run on a timer.

<<<<<<< HEAD
The merge step maps the yearly workbook sheets to one schema. The 2022–2023
sheet has unreliable headers, so its column mapping is positional and marked
unverified in the output. Validate that sheet's mapping against an authoritative
codebook before relying on its records for analysis.

=======
>>>>>>> f0509e131358cd860029098b69031757bf535eb6
## Run locally with Docker Compose

Docker Desktop is required. From the repository root:

1. Copy `.env.example` to `.env`.
<<<<<<< HEAD
2. Set `AIRFLOW_ADMIN_USERNAME`, a unique `AIRFLOW_ADMIN_PASSWORD`, and the Databend `DATABEND_DSN` in `.env`. For Databend Cloud, include the warehouse parameter in the DSN, for example `databend://user:password@host:443/database?warehouse=compute_wh`. URL-encode special characters in credentials.
=======
2. Set a unique `AIRFLOW_ADMIN_PASSWORD` and the Databend `DATABEND_DSN` in `.env`. For Databend Cloud, use the warehouse parameter in the DSN, for example `databend://user:password@host:443/database?warehouse=compute_wh`. URL-encode special characters in credentials.
>>>>>>> f0509e131358cd860029098b69031757bf535eb6
3. Start the Airflow services:

   ```powershell
   docker compose up --build
   ```

4. Open [http://localhost:8080](http://localhost:8080), sign in with the Airflow credentials from `.env`, and trigger `cholera_data_pipeline`.

The Postgres service in Compose is only Airflow's metadata database; cholera records are loaded to Databend. Source and generated project files are mounted into the Airflow containers, so the cleaned CSV and standardized workbook are also written to the local `Cleaned_Dataset` folder.

Stop the services with `docker compose down`. The Airflow metadata volume is retained unless explicitly removed.

## Run the pipeline stages manually

With Python dependencies installed (`pandas`, `numpy`, `openpyxl`, and `databend-driver`) and `DATABEND_DSN` set:

```powershell
python -m pip install -r airflow\requirements.txt
python Cleaning_Scripts\merging_script.py
python Cleaning_Scripts\clean_cholera_data.py
python Cleaning_Scripts\push_to_databend.py
```

The Databend loader reads `DATABEND_DSN` from the environment and loads to `cholera_cases` by default. Override the destination with `--table`.

<<<<<<< HEAD
## Run the dashboard

The Streamlit dashboard reads `Cleaned_Dataset/cleaned_cholera_data.csv` directly:

```powershell
python -m pip install -r dashboard\requirements.txt
python -m streamlit run dashboard\app.py
```

Use the sidebar to filter records by year, county, sex, and recorded outcome. The dashboard shows record counts, age distribution, and breakdowns by year, county, and outcome. These are counts from the line list, not population-adjusted rates.

=======
>>>>>>> f0509e131358cd860029098b69031757bf535eb6
## Tests

```powershell
python -m unittest discover -s tests
```
