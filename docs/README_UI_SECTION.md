## Model optimization and explainable AI

Five candidate families were tuned with Optuna using chronological folds and training-only sample weighting. The original Random Forest remained the selected model on the predefined combined validation objective (0.75 MAE + 0.25 balanced MAE). XGBoost improved validation macro F1 (0.353 → 0.411) and balanced MAE (0.996 → 0.922), with higher overall MAE. Rare-score recognition remains weak; no independent improvement is claimed.

![Validation comparison](docs/images/validation_comparison.png)

![Permutation importance](docs/images/feature_importance.png)

![Approximate SHAP importance](docs/images/shap_importance.png)

The SHAP analysis uses eight validation examples and sixteen training background rows; feature importance is exploratory, not causal. Experiments are logged locally with MLflow.

## Interactive local application

FastAPI provides warehouse analytics and historical fatigue inference; Streamlit provides seven pages for project overview, sports analytics, cardiovascular health, WHO trends, fatigue replay, model evaluation and explainability. See [UI setup](UI_SETUP.md) and [application setup](PHASE10_SETUP.md). The application is a research prototype, not a clinical or injury-risk tool.
