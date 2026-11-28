# Athlete360 AI

**Sports analytics · Data engineering · Predictive machine learning**

An end-to-end data science portfolio project exploring athlete wellness, training load and public-health indicators. It combines reproducible Python pipelines, a PostgreSQL warehouse, statistical analysis and a next-day fatigue prediction experiment. Built as a research prototype for sports performance analytics, not a clinical decision system.

![Python](https://img.shields.io/badge/Python-3.10-blue) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue) ![scikit-learn](https://img.shields.io/badge/scikit--learn-1.7.2-orange) ![Tests](https://img.shields.io/badge/tests-65%20passed-brightgreen)

## Project at a glance

| Data warehouse | Athlete cohort | ML experiment | Quality assurance |
| --- | --- | --- | --- |
| 48,331 records across 8 tables | 50 football athletes | 16,992 labelled athlete-days; 113 retained features | 65 automated tests passed locally |

## 1. Predictive analytics — next-day fatigue

**Question:** Can wellness and training history available through the end of day *t* predict the recorded fatigue score (1–5) on day *t+1*?

Random Forest was selected by validation MAE from three fitted regression models and two baselines. On later held-out dates, it achieved **MAE 0.373**, **RMSE 0.534** and **69.13% rounded accuracy**. Against the persistence baseline, MAE improved by 1.76% and RMSE by 20.61%; the gain in MAE is modest and has not been established as statistically reliable.

![Test comparison: MAE and RMSE](docs/images/model_comparison.png)

| Model | Validation MAE | Test MAE | Test RMSE | Test rounded accuracy | Test macro F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Random Forest** | **0.3431** | **0.3730** | **0.5342** | **69.13%** | 0.3140 |
| Histogram Gradient Boosting | 0.3506 | — | — | — | — |
| Persistence baseline | 0.3522 | 0.3797 | 0.6728 | 65.45% | 0.4020 |
| Ridge | 0.3643 | — | — | — | — |
| Median baseline | 0.3676 | 0.3828 | 0.6457 | 63.43% | 0.1552 |

Only the validation winner and predefined baselines were evaluated on the test set. The model's average error is lower, but persistence performs better on macro F1.

![Random forest confusion matrix](docs/images/fatigue_confusion_matrix.png)

**Error analysis:** the model recognizes score 3 well (91.34% recall), but never predicts scores 1 or 5 after rounding. It should not be relied on to detect extreme fatigue. Athlete-weighted test MAE is 0.394. These findings are reported rather than hidden behind aggregate accuracy.

## 2. Exploratory data analysis

### Athlete monitoring — SoccerMon

The dataset contains 36,550 athlete-day slots for 50 players across two teams. Only 16,992 have recorded fatigue scores. Reporting coverage differs between Team A (55.83%) and Team B (35.52%); athlete availability and monitoring periods may contribute to the missingness. Several training variables are highly correlated, while same-day wellness variables show stronger associations with fatigue than recorded training load.

![Fatigue reporting coverage by team](docs/images/fatigue_coverage.png)

![Exploratory wellness and load Spearman correlations](docs/images/sports_correlations.png)

### Cardiovascular health — CDC NHANES

Self-reported coronary heart disease was more common in older groups within the unweighted adult sample. These sample proportions are descriptive and not nationally representative prevalence estimates.

![Self-reported CHD by age group](docs/images/chd_by_age.png)

### Public-health trends — WHO

Compare obesity and physical inactivity across Morocco, Algeria, Tunisia, France, Spain and the United States, preserving original indicator dimensions and uncertainty bounds. In the collected WHO estimates, Moroccan adult obesity rose from 6.02% (1980) to 21.56% (2024), both sexes aged 18+.

![WHO time series, original estimates and Moroccan uncertainty bounds](docs/images/who_health_trends.png)

## 3. Architecture

```mermaid
flowchart TD
    S[SoccerMon] --> C[Collection and profiling]
    N[CDC NHANES] --> C
    W[WHO GHO] --> C
    C --> Q[Cleaning and validation]
    Q --> P[Parquet datasets]
    P --> DB[(PostgreSQL 16: three separate schemas)]
    DB --> E[EDA and statistical analysis]
    DB --> F[SoccerMon feature engineering]
    F --> M[Chronological train / validation / test]
    M --> L[scikit-learn training and evaluation]
    L --> R[Aggregate reports and private model export]
```

| Source | Data stored | Purpose |
| --- | ---: | --- |
| [SoccerMon](https://zenodo.org/records/10033832) | 37,025 rows across five tables | Longitudinal athlete wellness, load, injury/illness and session records |
| [CDC NHANES 2017–2018](https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2017-2018) | 9,254 participants | Cross-sectional health analytics |
| [WHO Global Health Observatory](https://www.who.int/data/gho/info/gho-odata-api) | 2,052 aggregate records | Country-level obesity and inactivity trends |

The sources represent different populations; there are no artificial person-level joins across them. Only SoccerMon is used in the trained model.

## 4. Methodology and reproducibility

- Collection: public data sources, Python requests, source-specific profiling and validation.
- Warehouse: Docker Compose, PostgreSQL, SQLAlchemy/psycopg, eight physical tables and SQL views.
- Analysis: Pandas, NumPy, SciPy, Matplotlib, Plotly; Spearman correlation, athlete-cluster bootstrap, exploratory within-athlete regression and educational Wilson/chi-square references. NHANES reference intervals and tests do not account for its complex survey design.
- Features: current scores, exact-day lags, backward-looking rolling windows, recorded training-load aggregates and missingness indicators. The original precomputed training aggregates are excluded from model inputs. 115 candidate features; 113 retained after training-only constant/all-missing filtering.
- Leakage safeguards: features use no future dates; labels are never imputed; model preprocessing is fitted on training only; IDs, teams and dates are excluded from model inputs.

| Split | Labelled rows | Actual target dates |
| --- | ---: | --- |
| Training | 9,157 | 2020-01-09 to 2021-03-14 |
| Validation | 4,029 | 2021-03-15 to 2021-08-07 |
| Test | 3,806 | 2021-08-08 to 2021-12-31 |

## 5. Run locally (Windows PowerShell)

Prerequisites: Python 3.10, Docker Desktop / Compose v2, VS Code Python and Jupyter extensions. From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-ml.txt
python -m pytest -q
python main.py --collect
python main.py --profile
python main.py --clean
$env:ATHLETE360_DB_PASSWORD = Read-Host "Local PostgreSQL password"
docker compose -f compose.warehouse.yaml up -d --wait
python main.py --warehouse
python main.py --eda
python main.py --stats
python main.py --features
```

Use a private local database password; do not commit it. Collection requires internet access and current source availability. Open [the local ML notebook](notebooks/Athlete360_08_Fatigue_ML_local.ipynb) with the `.venv` kernel and execute cells in order. It automatically locates the latest completed feature export and saves evaluation reports and the private model under `reports/ml/`. The notebook verifies file hashes and the chronological split before training.

## 6. Limitations

- This is a retrospective holdout: earlier exploratory analysis used the full date range. It is not independent prospective validation.
- The same athlete cohort may appear across time splits; performance for new athletes is not established.
- Missing outcomes are excluded, which can introduce selection bias. Day-level records do not prove actual feature availability times. Training-load zeros are retained as recorded, not assumed to indicate rest.
- Rare-score recognition is poor. No medical diagnosis, injury-risk prediction, causal inference or production deployment is claimed.
- Raw/processed data, row-level exports, trained artifacts and secrets are not distributed. Review each source's usage terms before reproducing or publishing outputs. Included plots are aggregate summaries of the observed experiment, with the confusion matrix and model comparison recreated from reported results.

## References

SoccerMon dataset paper: [Scientific Data, 2024](https://doi.org/10.1038/s41597-024-03386-x). NHANES and WHO data documentation are linked above. Results reflect the locally collected snapshot; upstream estimates may change.


## Model optimization and explainable AI

Five candidate families were tuned with Optuna using chronological folds and training-only sample weighting. The original Random Forest remained the selected model on the predefined combined validation objective (0.75 MAE + 0.25 balanced MAE). XGBoost improved validation macro F1 (0.353 → 0.411) and balanced MAE (0.996 → 0.922), with higher overall MAE. Rare-score recognition remains weak; no independent improvement is claimed.

![Validation comparison](docs/images/validation_comparison.png)

![Permutation importance](docs/images/feature_importance.png)

![Approximate SHAP importance](docs/images/shap_importance.png)

The SHAP analysis uses eight validation examples and sixteen training background rows; feature importance is exploratory, not causal. Experiments are logged locally with MLflow.

## Interactive local application

FastAPI provides warehouse analytics and historical fatigue inference; Streamlit provides seven pages for project overview, sports analytics, cardiovascular health, WHO trends, fatigue replay, model evaluation and explainability. See [UI setup](UI_SETUP.md) and [application setup](PHASE10_SETUP.md). The application is a research prototype, not a clinical or injury-risk tool.
