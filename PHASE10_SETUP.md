# Phase 10 — Application and local deployment

This is an additive update: it does not change Phase 8, Phase 9, the warehouse or the README. Run commands from the repository root in the active `.venv`. No cloud deployment or public exposure is implied. The API and Streamlit bind to localhost; the replay data is private and must not be shared publicly. Use permitted aggregate or synthetic data for any future public demo. Joblib can execute arbitrary code; load only your own trusted artifacts.

## 1. Install and prepare the original model

```powershell
python -m pip install -r requirements-app.txt
python -m pytest tests/test_application.py -q
Get-ChildItem -Path .\notebooks,.\reports,.\athlete360_ml_results -Filter fatigue_model.joblib -Recurse -ErrorAction SilentlyContinue | Select-Object FullName
```

The original notebook exports to `athlete360_ml_results/` relative to its working directory; the corrected local notebook exports to `reports/ml/`. Pick the real Phase 8 model on your machine, not a synthetic model. Example when the original notebook saved under `notebooks`:

```powershell
New-Item -ItemType Directory -Force .\reports\serving
Copy-Item .\notebooks\athlete360_ml_results\fatigue_model.joblib .\reports\serving\fatigue_model.joblib
Copy-Item .\notebooks\athlete360_ml_results\ml_summary.json .\reports\serving\ml_summary.json
Copy-Item .\reports\features\20261128T054927Z_211a9a92\validation.csv .\reports\serving\validation.csv
```

Adjust the model and summary source paths to match the search results. Keep `reports/`, `athlete360_ml_results/`, `.env*`, and `*.joblib` ignored by Git. Only use private data locally. The replay page uses validation inputs, never reads target values, and exposes no identifiers. It is not real-time inference or a clinical alert. The generic `/predict` endpoint accepts the exact engineered feature vector from the model contract, not raw questionnaires.

## 2. Start PostgreSQL and API

```powershell
$env:ATHLETE360_DB_PASSWORD = Read-Host "Enter your local PostgreSQL password"
docker compose -f compose.warehouse.yaml up -d --wait
python -m uvicorn app.api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs. Check `/health`, `/sports/monthly`, `/model`, and `/replay/0`. `/health` only indicates the API process is alive. If warehouse tables are missing, run `python main.py --warehouse` before starting the API. The password must match your existing PostgreSQL volume; changing the environment variable alone does not rotate an existing database user's password.

## 3. Start dashboard (new PowerShell terminal, same repo and active virtual environment)

```powershell
python -m streamlit run app/dashboard.py --server.address 127.0.0.1 --server.port 8501
```

Open http://127.0.0.1:8501. Check all five pages. Take screenshots of aggregate sports, CDC, WHO and model evaluation pages for the README; avoid private replay data. WHO series use exact source dimension codes, not pooled estimates. CDC counts are unweighted descriptive sample estimates. Sports reporting slots are not confirmed active-roster days.

## 4. Switch to a Phase 9 model only after reviewing validation results

Do not choose based on old test results. Phase 9 uses a different selection objective and previously inspected validation dates, so improvements are exploratory. Keep Phase 8 intact. If the chosen optimized model is suitable, stop the API and dashboard. Copy the selected run's `optimized_fatigue_model.joblib` to `reports/serving/fatigue_model.joblib` and `optimization_summary.json` to `reports/serving/ml_summary.json`, then restart both processes. The inference adapter supports both bundle formats, including cumulative ordinal predictions and baselines. Install matching model-library versions from the run's summary; serialized artifacts are not guaranteed portable between versions. Phase 9 does not independently evaluate the selected model on new data.

## 5. Optional local Docker deployment

Stop local API/dashboard first. From the original repository root, use the same warehouse Compose project and password:

```powershell
docker compose -f compose.warehouse.yaml -f compose.app.yaml up -d --build
```

For an optimized artifact that uses XGBoost, LightGBM or CatBoost, set `$env:ATHLETE360_APP_REQUIREMENTS = 'requirements-app-optimized.txt'` before building. Align dependency versions with your training environment before relying on Docker inference. Both app services read `reports/serving` as a read-only mount; no private model or data is baked into the images. Ports are bound to loopback. To stop only app containers (leave warehouse running):

```powershell
docker compose -f compose.warehouse.yaml -f compose.app.yaml stop api dashboard
```

The included workflow tests the application on pushes and pull requests. It does not deploy anywhere. Check existing `.dockerignore` before extracting if you already have one, and merge rather than replace any custom rules.

## 6. Publish code and screenshots

```powershell
New-Item -ItemType Directory -Force docs/images
# Save your actual dashboard screenshot(s) here, then edit README.
git status
git add app tests/test_application.py requirements-app.txt requirements-app-optimized.txt Dockerfile.app compose.app.yaml .dockerignore .github/workflows/app-tests.yml PHASE10_SETUP.md
# After reviewing README/screenshots, stage them explicitly too.
git diff --cached --name-only
```

No private records, artifacts, database passwords or notebook outputs should be staged. Add the README screenshot Markdown only once a real screenshot exists:

```markdown
## Interactive application

Local FastAPI + Streamlit prototype with team/month filters, unweighted CDC sample analysis, exact WHO series and historical fatigue inference.

![Sports dashboard](docs/images/dashboard_sports.png)
```

Verification scope: seven application tests run with synthetic data and mocked database requests. Real PostgreSQL SQL, Streamlit rendering, Docker builds and GitHub Actions require verification in your environment. No live drift monitoring, cloud deployment or public demo is included in this minimal release. Logs record generic failures without feature values or credentials.
