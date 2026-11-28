"""Local inference; load only trusted, locally trained joblib artifacts."""
import os
from functools import lru_cache
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

@lru_cache(maxsize=1)
def load_bundle():
    path = Path(os.getenv('ATHLETE360_MODEL_PATH', 'reports/serving/fatigue_model.joblib'))
    bundle = joblib.load(path)
    if not isinstance(bundle, dict) or bundle.get('target') != 'target_fatigue':
        raise ValueError('Unexpected model bundle')
    if bundle.get('range') != [1, 5]:
        raise ValueError('Unexpected prediction scale')
    return bundle

def model_name(bundle):
    return bundle.get('family', bundle.get('model_name'))

def columns(bundle):
    return list(bundle['feature_columns'])

def predict(bundle, values):
    name = model_name(bundle)
    cols = columns(bundle)
    if set(values) != set(cols):
        raise ValueError('Supply exactly the model feature columns')
    X = pd.DataFrame([{k: np.nan if values[k] is None else values[k] for k in cols}], columns=cols, dtype=float)
    if np.isinf(X.to_numpy()).any():
        raise ValueError('Infinite feature values are invalid')
    if name == 'median':
        p = bundle['baseline_median']
    elif name == 'persistence':
        p = X['fatigue_t0'].fillna(bundle['baseline_median']).iloc[0]
    elif name == 'ordinal_hgb':
        q = [float(m) if isinstance(m, (float,int)) else float(m.predict_proba(X)[0,1]) for m in bundle['model']]
        p = 1 + np.minimum.accumulate(q).sum()
    else:
        estimator = bundle.get('model', bundle.get('pipeline'))
        p = estimator.predict(X)[0]
    if not np.isfinite(p):
        raise ValueError('Nonfinite prediction')
    p = float(np.clip(p, 1, 5))
    return {'model': name, 'predicted_score': p, 'rounded_score': int(np.rint(p)), 'scale': [1,5], 'horizon': 'next calendar day', 'warning': 'Research prototype; not a clinical or extreme-fatigue alert.'}

@lru_cache(maxsize=2)
def replay_data(cols):
    path = Path(os.getenv('ATHLETE360_REPLAY_PATH', 'reports/serving/validation.csv'))
    # Read model inputs only, not identifiers or outcomes. Median still needs row count.
    usecols = list(cols) or ['feature_date']
    return pd.read_csv(path, usecols=usecols)

def replay(bundle, row):
    cols = columns(bundle)
    df = replay_data(tuple(cols))
    if not 0 <= row < len(df):
        raise ValueError('Row outside replay dataset')
    record = df.iloc[row]
    return predict(bundle, {k: None if pd.isna(record[k]) else float(record[k]) for k in cols})
