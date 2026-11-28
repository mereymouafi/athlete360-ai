# Athlete360 AI — Phase 3

Extract this update into the existing project root (where `main.py` is). It replaces `main.py` from Phase 2 and adds `src/cleaning` and `tests/test_cleaning.py`. It contains no data, no virtual environment and no old collectors. No new dependency is needed if the original requirements are installed (including pyarrow).

```powershell
Copy-Item main.py main.py.phase2.bak
Expand-Archive -Path "$HOME\Downloads\athlete360_cleaning_update.zip" -DestinationPath . -Force
python -m pytest -v
python main.py --clean
Get-Content reports/cleaning/cleaning_summary.json
```

Use `--source soccermon`, `--source cdc` or `--source who` to run separately. Earlier `--collect` and `--profile` commands remain available. Add `data/processed/` and `*.bak` to `.gitignore` before committing. Do not publish athlete records without checking licensing and privacy requirements.

## Outputs
- SoccerMon: `athlete_daily.parquet` (15 metrics reshaped and joined on athlete/date), `game_performance.parquet`, `injury.parquet`, `illness.parquet`, `session_payloads.parquet` (nested payload per athlete, not one row per session). Event timestamps and duplicates are preserved for review. Missing wellness observations stay missing. Training zeroes are not assumed to mean rest. Provisional ranges are flagged only, never clipped.
- CDC: `participants.parquet`, selected fields from all nine files, validated one-to-one left joins to demographics, special codes recoded by variable, survey weights preserved. No participant exclusion or feature imputation. BP averages are exploratory, not a clinical calculation. Disease-history labels are cross-sectional. See the variable mapping in `cdc_cleaner.py`.
- WHO: `physical_inactivity.parquet`, `adult_obesity.parquet`, retained indicator dimensions and bounds, composite key and range checks. Do not pool different age/sex groups or countries without justification.
- Reports: `reports/cleaning/*_cleaning.json` and `cleaning_summary.json` with row counts, missingness, duplicate counts and source statuses. A failed source can leave older/partial outputs; only use outputs from a successful current run. Raw files are never changed.

This phase deliberately postpones event-level timestamp normalization, full session flattening, SQL storage, model targets, imputation, causal feature verification and clinical or population inference. Raw files were not available to test against, so inspect any error and share the summary. Parquet writing requires pyarrow, which is part of your original requirements. The local testing environment lacks pyarrow; tests mock output writing. No claims of clinical validity.

## Documentation
- SoccerMon: https://www.nature.com/articles/s41597-024-03386-x ; https://zenodo.org/records/10033832
- NHANES: https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2017-2018 ; https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/PAQ_J.htm ; https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/MCQ_J.htm ; https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPQ_J.htm
- WHO: https://www.who.int/data/gho/info/gho-odata-api
