# Athlete360 AI — Phase 2: Data Understanding & Profiling

## Install the update (Windows / VS Code)
Extract this ZIP into a temporary folder, then copy **the contents** of the extracted folder into the existing `athlete360_collection` project root (where your current `main.py` lives). Accept replacement of `main.py`. Merge the `src` and `tests` folders; do not delete them. The patch does not contain your data, original collection modules, virtual environment, requirements.txt, or Git metadata. Keep your existing files and pytest==8.3.5 pin.

Run from the project root in your already activated environment:

```powershell
python -m pytest -v
python main.py --profile
Get-Content reports/profiling/profiling_summary.json
```

Optional: `python main.py --profile --source soccermon` (or `cdc` or `who`). Existing `--collect` commands still work. No new packages required beyond existing dependencies. The profiling command does not request network resources or modify raw files.

## Expected inputs and outputs
The expected 30 inputs are 19 extracted SoccerMon files, nine CDC XPT files, and two WHO JSON files. The ZIP itself is not profiled a second time. Each file is inspected separately.

Reports under `reports/profiling/`: `soccermon_profile.json`, `cdc_profile.json`, `who_profile.json`, and `profiling_summary.json`. The summary is for the latest run; source-specific runs replace only that source report and the summary. Check the failure count before proceeding. Reports may contain sensitive dataset statistics; keep reports local unless reviewed. Your existing .gitignore excludes reports.

## What the profiler measures
Rows and columns as stored, field data types, null counts and percentages, cardinality, exact row duplicates, numeric summaries, candidate IQR outliers, CDC SEQN key completeness and survey design columns, WHO country/year/dimension information, and candidate SoccerMon identifier/date fields. ISO date ranges are reported when detected. Nested session JSON layouts are inspected conservatively; row counts do not necessarily equal sessions. No record deletion, imputation, joins, outlier removal, survey recoding, or ML training.

## Scientific review still required
Consult the SoccerMon paper and CDC codebooks before interpreting values; verify player/date keys and table orientation, survey missing-value codes and weights, WHO indicator definitions and subgroup dimensions. Numeric summaries are raw descriptive statistics, not weighted national estimates. An outlier candidate or duplicate is not automatically an error. No cross-source person-level join is appropriate.

Sources:
- https://www.nature.com/articles/s41597-024-03386-x
- https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2017-2018
- https://www.who.int/data/gho/info/gho-odata-api

## Validation status
Original collector tests and six new profiling tests were run on a local merged copy. The new tests use synthetic CSV/JSON, a mocked CDC reader, and a missing-file scenario. The actual downloaded datasets are on your PC; inspect the real reports after execution. No claim of real-data profiling success is made yet.
