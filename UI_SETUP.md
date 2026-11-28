# Athlete360 AI — dashboard upgrade

Apply from the repository root after extracting this archive. Back up any custom dashboard or theme changes first. The API, database, and trained model are unchanged. The theme uses the current Streamlit width API (Streamlit >=1.51).

```powershell
$run = '.\reports\ml_optimization\20261128T065025830111Z'
$dest = '.\reports\serving\optimization'
New-Item -ItemType Directory -Force $dest, '.\docs\images' | Out-Null
foreach ($file in @('optimization_summary.json','feature_importance.csv','shap_importance.png')) {
    Copy-Item (Join-Path $run $file) $dest -Force
}
foreach ($file in @('validation_comparison.png','feature_importance.png','shap_importance.png')) {
    Copy-Item (Join-Path $run $file) '.\docs\images\' -Force
}
```

Use the same local API on port 8000; restart only Streamlit (Ctrl+C in its terminal):

```powershell
python -m streamlit run app/dashboard.py --server.address 127.0.0.1 --server.port 8501
```

Open http://127.0.0.1:8501 and check all seven pages. The overview has fixed documented run statistics. The optimization page reads the private aggregate report files from `reports/serving/optimization`, already mounted read-only by compose.app.yaml. The original serving model is retained. This archive contains no data, models or real report files.

For the README: review the three copied charts for sensitive content, then append the contents of `docs/README_UI_SECTION.md` (once) to the existing README. Take real dashboard screenshots after verifying the pages; add them separately. Do not commit reports, model files, row-level data, credentials or notebook outputs containing individual records.

Optional Docker build: stop local API and Streamlit first to free ports; set the existing PostgreSQL password in the same PowerShell session. Run `docker compose -f compose.warehouse.yaml -f compose.app.yaml up -d --build`. The Dockerfile now also copies the Streamlit theme. Do not remove the database volume.
