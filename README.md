# Athlete360 AI — Phase 1: Data collection

Python 3.10+; PowerShell from the extracted project directory:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py --collect --source soccermon
.venv\Scripts\python.exe main.py --collect
.venv\Scripts\python.exe -m pytest -q
```

Run with `--source cdc` or `--source who` to collect individually, and `--force` to refresh. Each run replaces `reports/collection_report.json`; the raw files remain. No API keys required for these public endpoints. Remote services can change or be unavailable. Inspect the report before proceeding.

## Sources
- SoccerMon: https://zenodo.org/records/10033832 (subjective archive only; verifies published MD5). See https://doi.org/10.1038/s41597-024-03386-x and review data-use terms before redistribution.
- CDC NHANES 2017–2018: https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2017-2018 (XPT; header validation only, full schema validation belongs to the next phase).
- WHO GHO: https://www.who.int/data/gho/info/gho-odata-api (adult physical inactivity and obesity, six selected countries; all years and returned sex groups).

WHO responses are stored in a JSON envelope containing the original returned records and request URL; no records are transformed. The sources are different populations and must not be joined at individual level. WHO indicators are aggregate data. CDC survey design and weights must be respected during analysis. No clinical use is intended.

Data are not bundled and external downloads must be run locally. Raw data and reports are gitignored by default.
