# Athlete360 AI — Sports & Health Analytics

**End-to-end Data Science | Predictive ML | Explainable AI | Interactive dashboard**

[![Open Streamlit app](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://athlete360-ai-morocco.streamlit.app/) 
![Python 3.10](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.7.2-F7931E?logo=scikitlearn&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![MLflow](https://img.shields.io/badge/MLflow-Experiment%20tracking-0194E2?logo=mlflow&logoColor=white)

**[Launch the hosted Streamlit interface](https://athlete360-ai-morocco.streamlit.app/) · [Source code](https://github.com/mereymouafi/athlete360-ai)**

Athlete360 AI is a research portfolio project that explores athlete wellness, training load and population health, and predicts recorded next-day fatigue using longitudinal football data. It connects reproducible data pipelines, statistical analysis, machine learning, model explainability and interactive visualization.

> **Deployment status:** Streamlit interface deployed on Community Cloud. The full analytics and historical prediction workflow is designed for local FastAPI, PostgreSQL and private model/report files. Cloud access to all backend-dependent pages has not been independently verified. This is not a clinical or injury-risk decision system.

## Project at a glance

| Warehouse | Sports cohort | Predictive ML | Quality assurance |
| :--- | :--- | :--- | :--- |
| **48,331** records / 8 tables | **50** athletes / 2 teams | **0.373** test MAE / 113 retained features | **65** pipeline tests passed in the local run |

![Local sports analytics dashboard preview](docs/images/dashboard_sports_preview.png)

*Actual screenshot of the local sports analytics interface before the final visual upgrade.*

## 1. Interactive application

The Streamlit dashboard has seven sections: project overview, sports analytics, cardiovascular health, WHO trends, fatigue prediction, model evaluation, and optimization & explainability. The local application supports team/date filters, country-level indicator comparisons and historical feature-vector inference. The fatigue replay is not live athlete monitoring.

FastAPI exposes analytics and prediction endpoints; PostgreSQL stores the three independent data domains. Docker Compose and a GitHub Actions application-test workflow are included for reproducibility. Full containerized deployment and CI execution are not claimed as verified.

## 2. Data sources and architecture

| Source | Records | Purpose |
| :--- | ---: | :--- |
| [SoccerMon](https://zenodo.org/records/10033832) | 37,025 | Longitudinal football wellness, training load, event and session records |
| [CDC NHANES 2017–2018](https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2017-2018) | 9,254 | Cross-sectional cardiovascular and health analytics |
| [WHO Global Health Observatory](https://www.who.int/data/gho/info/gho-odata-api) | 2,052 | Country-level obesity and physical inactivity trends |
| **Total** | **48,331** | **Eight PostgreSQL tables** |

These datasets describe different populations and are not joined at individual level. Only SoccerMon is used for fatigue prediction.

```mermaid
flowchart TD
    S[SoccerMon] --> ETL[Python collection, profiling and cleaning]
    C[CDC NHANES] --> ETL
    W[WHO GHO] --> ETL
    ETL --> P[Validated Parquet datasets]
    P --> DB[(PostgreSQL - 3 independent schemas)]
    DB --> E[EDA and statistical analysis]
    DB --> F[SoccerMon temporal feature engineering]
    F --> T[Chronological train / validation / test]
    T --> M[ML training and baseline evaluation]
    M --> O[Optuna and model comparison]
    O --> X[SHAP and permutation importance]
    O --> L[MLflow experiment tracking]
    O --> R[Selected Random Forest]
    DB --> API[FastAPI analytics and inference]
    R --> API
    API --> UI[Streamlit dashboard - local full stack]
    E --> UI
    X --> UI
```

## 3. Exploratory data analysis and statistics

### Sports performance — SoccerMon

36,550 athlete-day slots contain 16,992 recorded fatigue scores (46.5% coverage). Team A has 55.83% reporting coverage and Team B 35.52%. The calendar grid does not establish confirmed active-roster days; missingness may bias comparisons.

![Fatigue reporting coverage](docs/images/fatigue_coverage.png)

![Sports wellness and load correlations](docs/images/sports_correlations.png)

### Cardiovascular health — CDC NHANES

Self-reported coronary heart disease is more common among older adults within the unweighted sample. These descriptive results are not nationally representative estimates. Wilson intervals and chi-square tests are included as educational references, not survey-design-adjusted inference.

![Self-reported CHD by age](docs/images/chd_by_age.png)

### Global health trends — WHO

Exploration of obesity and inactivity across Morocco, Algeria, Tunisia, Spain, France and the United States, preserving indicator dimensions and published uncertainty bounds.

![WHO health trends](docs/images/who_health_trends.png)

## 4. Predictive machine learning — next-day fatigue

**Task:** Predict the recorded fatigue score (1–5) for calendar day *t+1* from data through the end of day *t*. Candidate features include exact-day lags, rolling wellness summaries, training load and missingness indicators. Actual feature submission times are not verified.

115 candidate features were generated; 113 varying features were retained using the training data only. Model preprocessing is fitted on training data, missing labels are never imputed, and athlete IDs, team and dates are not model inputs.

| Temporal split | Labelled observations | Target dates |
| :--- | ---: | :--- |
| Train | 9,157 | 2020-01-09 to 2021-03-14 |
| Validation | 4,029 | 2021-03-15 to 2021-08-07 |
| Test | 3,806 | 2021-08-08 to 2021-12-31 |

Random Forest was selected by validation MAE from Ridge, Histogram Gradient Boosting, Random Forest and two baselines.

| Model | Test MAE ↓ | Test RMSE ↓ | Rounded accuracy ↑ | Macro F1 ↑ |
| :--- | ---: | ---: | ---: | ---: |
| **Random Forest** | **0.3730** | **0.5342** | **69.13%** | 0.3140 |
| Persistence baseline | 0.3797 | 0.6728 | 65.45% | **0.4020** |
| Median baseline | 0.3828 | 0.6457 | 63.43% | 0.1552 |

Compared with persistence, Random Forest reduced MAE by 1.76% and RMSE by 20.61%. The MAE improvement is modest and statistical reliability has not been established.

![Test model comparison](docs/images/model_comparison.png)

![Test confusion matrix](docs/images/fatigue_confusion_matrix.png)

**Error analysis:** Score 3 recall is 91.34%, but scores 1 and 5 are never predicted after rounding. Athlete-weighted test MAE is 0.394. The model is not suitable for reliable extreme-fatigue detection.

## 5. Model optimization and experiment tracking

Optuna explored five model families using expanding-window cross-validation, training-only sample weighting and a combined selection objective: **0.75 × MAE + 0.25 × balanced MAE**. Balanced MAE gives equal importance to each observed fatigue score. Six trials per family and three chronological folds per trial were configured. MLflow tracked experiments locally.

| Model | Validation MAE ↓ | Balanced MAE ↓ | Combined objective ↓ | Macro F1 ↑ |
| :--- | ---: | ---: | ---: | ---: |
| **Original Random Forest** | 0.3431 | 0.9959 | **0.506278** | 0.3529 |
| Tuned XGBoost | 0.3689 | **0.9219** | 0.507139 | **0.4110** |
| Tuned LightGBM | 0.3467 | 0.9904 | 0.507637 | 0.3558 |
| Tuned ordinal HGB | **0.3403** | 1.0103 | 0.507792 | 0.3453 |
| Tuned Random Forest | 0.3525 | 0.9761 | 0.508395 | 0.3659 |
| Tuned CatBoost | 0.3686 | 0.9346 | 0.510076 | 0.3777 |
| Persistence | 0.3522 | 1.0210 | 0.519406 | 0.3565 |
| Median | 0.3676 | 1.2000 | 0.575689 | 0.1563 |

![Exploratory optimization comparison](docs/images/optimization_comparison_readme.png)

XGBoost improved validation macro F1 from 0.353 to 0.411 and balanced MAE from 0.996 to 0.922, at the cost of higher overall MAE. The original Random Forest retained the best predefined combined objective and was selected for serving. No new independent test data were evaluated in Phase 9. These comparisons are exploratory.

## 6. Explainable AI

Permutation importance and approximate SHAP analysis identify historical fatigue averages and current training load as prominent predictive inputs.

![Top permutation importance features](docs/images/permutation_importance_readme.png)

![SHAP importance from actual notebook output](docs/images/shap_importance_readme.png)

The SHAP run used eight validation observations and sixteen training background observations. These explanations describe model behavior, not causal effects or clinical recommendations. The small SHAP sample limits the scope of interpretation.

## 7. Technology stack

| Area | Tools |
| :--- | :--- |
| Data engineering | Python, Pandas, NumPy, Requests, Parquet, PostgreSQL, SQLAlchemy |
| Statistics & visualization | SciPy, Matplotlib, Plotly, Spearman correlation, cluster bootstrap |
| Machine learning | Scikit-learn, Random Forest, Ridge, Histogram Gradient Boosting, XGBoost, LightGBM, CatBoost |
| Optimization & explainability | Optuna, SHAP, permutation importance, MLflow |
| Application | FastAPI, Streamlit, Joblib |
| Engineering & delivery | Pytest, Docker Compose, GitHub Actions, Streamlit Community Cloud |

## 8. Reproduce locally

Prerequisites: Python 3.10, Docker Desktop / Compose v2, internet access for data collection. From the repository root, create and activate your environment (Windows PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-app.txt
python -m pip install -r requirements-warehouse.txt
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

Open the local [baseline ML notebook](notebooks/Athlete360_08_Fatigue_ML_local.ipynb) and [optimization notebook](notebooks/Athlete360_09_Model_Optimization.ipynb). Run using the same environment; install the optimization libraries before Phase 9:

```powershell
python -m pip install optuna xgboost lightgbm catboost shap mlflow
```

Follow [application setup](PHASE10_SETUP.md) and [dashboard setup](UI_SETUP.md) to prepare the private model and reports, then start the API and the dashboard in separate terminals:

```powershell
python -m uvicorn app.api:app --host 127.0.0.1 --port 8000
```

```powershell
python -m streamlit run app/dashboard.py --server.address 127.0.0.1 --server.port 8501
```

Local API documentation: http://127.0.0.1:8000/docs. Local dashboard: http://127.0.0.1:8501. Docker application configuration is provided as an optional alternative. The hosted Streamlit frontend does not automatically host the local database or API.

## 9. Limitations and responsible use

- Retrospective evaluation, with earlier EDA covering the full date range and validation dates reused in optimization. Not independent prospective validation.
- Athletes can appear across time splits; generalization to unseen athletes is not established.
- Missing labels and unverified feature availability may bias the results. Recorded training-load zeros are not assumed to indicate rest.
- Rare fatigue scores are poorly recognized. No medical diagnosis, injury-risk prediction, causal inference or production-grade clinical deployment is claimed.
- Raw data, processed individual records, model artifacts and credentials remain private. Review dataset terms before redistributing any outputs.
- The plots are aggregate results; the test and optimization comparison plots and permutation ranking are recreated from recorded metrics, and SHAP and dashboard previews are captured from actual local outputs.

## References

- SoccerMon: [Scientific Data (2024)](https://doi.org/10.1038/s41597-024-03386-x) · [Dataset](https://zenodo.org/records/10033832)
- [CDC NHANES 2017–2018](https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2017-2018)
- [WHO Global Health Observatory API](https://www.who.int/data/gho/info/gho-odata-api)

---

**Developed by Meryem OUAFI** · [GitHub](https://github.com/mereymouafi) · [Live Streamlit interface](https://athlete360-ai-morocco.streamlit.app/)
