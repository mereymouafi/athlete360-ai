# Athlete360 AI — Phase 5: Exploratory Data Analysis

This is an additive patch for Phase 4. Extract into the existing project root; it replaces `main.py` and adds `src/eda`, `tests/test_eda.py`, this file and `requirements-eda.txt`. It does not overwrite the warehouse, cleaning modules, original files or virtual environment.

## Run on Windows PowerShell

With `.venv` active, Docker Desktop running, and the Phase 4 warehouse already loaded:

```powershell
Copy-Item main.py main.py.phase4.bak
Expand-Archive -Path "$HOME\Downloads\athlete360_eda_update.zip" -DestinationPath "." -Force
python -m pip install -r requirements-eda.txt
python -m pytest -v
```

If the environment variable is missing in a new terminal, set the **same existing database password** (do not reset it or share it). `Read-Host` displays the typed value; do not share that portion of the terminal. If PostgreSQL is stopped, start it with the existing volume:

```powershell
$env:ATHLETE360_DB_PASSWORD = Read-Host "Enter existing PostgreSQL password"
docker compose -f compose.warehouse.yaml up -d --wait
python main.py --eda
Get-Content reports/eda/eda_summary.json
explorer .\reports\eda
```

If inside `psql`, type `\q` before running PowerShell commands. No new ingestion, cleaning or warehouse loading is required. `--eda --source soccermon`, `--eda --source cdc` or `--eda --source who` can run a single domain.

## Outputs

Each execution creates a fresh timestamped run folder under `reports/eda`. `eda_summary.json` points to the latest attempt and records completion status; only use a completed run as a complete analysis. Source directories contain:

- `soccermon`: team_summary.csv, monthly_trends.csv, fatigue_distribution.csv, athlete_weighted_summary.csv, descriptive_statistics.csv, spearman_correlations.csv, pairwise_counts.csv, fatigue_coverage.png, fatigue_distribution.png, correlations.png, fatigue_trends.html.
- `cdc`: descriptive_statistics.csv, condition_by_age.csv, spearman_correlations.csv, pairwise_counts.csv, sample_scope.csv, chd_by_age.png, correlations.png.
- `who`: trends.csv, series_coverage.csv, latest_estimates_by_dimension.csv, one interactive `indicator_N_trends.html` per indicator.

Open the HTML files in a browser; Plotly is embedded for offline viewing. CSV files are UTF-8 with BOM for Windows compatibility. Pairwise count matrices give the number of jointly observed values used in each correlation. The sports athlete-weighted summary gives equal weight to athletes with observed fatigue, unlike the pooled report-level mean. Both are descriptive and susceptible to missingness. Reports contain aggregated outputs, not participant-level records.

## Research limitations

- Sports: retain nulls; no global imputation. Athlete-day grid slots are not necessarily days of active monitoring. Reporting percentages describe the grid, not verified athlete compliance. Original score direction and training zero meanings require domain documentation. Correlations pool repeated observations and are not hypothesis tests or causal estimates. Do not treat 36,550 rows as independent people.
- CDC: adults 20+, unweighted sample summaries only. Binary condition percentages use known answers as denominators. Survey-weighted prevalence, design-based confidence intervals, adjusted analysis and clinical BP protocol are out of scope. Data are cross-sectional, not longitudinal risk labels.
- WHO: exact source indicator and dimension codes retained; estimates are not averaged across sexes or age dimensions. Original lower/upper bounds shown in hover details and retained in CSV; no new confidence interval calculation. Interpret dimension codes using official metadata before comparisons.
- All three domains stay separate. Injury/illness/performance events and nested sessions are deferred until event identity, deduplication and timing are reviewed. This phase only reads athlete_daily, participants and fact_prevalence.
- Tested locally against synthetic fixtures, including actual PNG and HTML file generation; no live PostgreSQL or real Parquet data was available in the test environment. No claims about real findings beyond the user's already verified SQL outputs.

## Git

Ensure `data/raw/`, `data/processed/`, `reports/`, `*.bak`, `.env` and `.venv/` are ignored. Review `git status` before committing. Never publish credentials or participant-level data.
