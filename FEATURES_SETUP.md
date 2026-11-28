# Athlete360 Phase 7 — Feature engineering

Extract into the existing project root; no extra dependencies beyond the previous phases.
Run `python -m pytest -v`, then `python main.py --features` with PostgreSQL running and the existing ATHLETE360_DB_PASSWORD environment variable set.
Read `reports/features/features_summary.json`. The timestamped folder contains train.csv, validation.csv, test.csv, feature_manifest.json and training_feature_quality.csv.

Task: forecast the next calendar day's recorded fatigue score (1–5) at end of day t. This is an exploratory regression/ordinal target, not a medical assessment. Cutoffs use the first 60%, next 20%, final 20% of eligible calendar dates, before dropping missing targets. No learned preprocessing is performed. The target is never imputed. Same athletes may appear across splits; evaluate unseen athletes separately if needed. Previous split history is allowed when it precedes the cutoff. The supplied dataset lacks verified measurement availability timestamps; this is a retrospective day-level assumption.

Use only feature_manifest.json `feature_columns` as X. Exclude target, date, athlete ID and team metadata. Keep the test set sealed until the model is selected. Fit all imputers, scalers and selectors on training only. Compare against train-median and last-observed-score baselines. Report MAE, RMSE and per-team performance; use the validation set for selection. Keep raw/processed data, reports and backups out of public GitHub; verify license and privacy before uploading row-level data to Colab. If needed use a private notebook and private storage or train locally instead.

We exclude precomputed ACWR, ATL, CTL, weekly load, monotony and strain until their time windows are verified. Instead derive backward-looking daily load features. Event and nested session data are deferred. Missing values remain missing, and recorded zeros are not interpreted as confirmed rest days. Actual statistical CSV outputs were not provided at implementation time, so no inferential feature selection is claimed.
