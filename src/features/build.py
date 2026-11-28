"""Build features without fitting any preprocessing on validation or test data."""
import numpy as np
import pandas as pd

WELLNESS = ('fatigue', 'mood', 'readiness', 'sleep_duration', 'sleep_quality', 'soreness', 'stress')
METRICS = (*WELLNESS, 'daily_load')
LAGS = (1, 3, 7)
WINDOWS = {7: 2, 14: 3, 28: 7}
META = ['athlete_id', 'team', 'feature_date', 'target_date']
TARGET = 'target_fatigue'


def build(df):
    required = ['date', 'athlete_id', 'team', *METRICS]
    if df.empty or not set(required).issubset(df.columns):
        raise ValueError('Missing feature input columns or empty dataset')
    df = df[required].copy()
    df['date'] = pd.to_datetime(df['date'], errors='raise')
    if df[['date','athlete_id','team']].isna().any().any() or df.duplicated(['athlete_id','date']).any():
        raise ValueError('Null or duplicate athlete/date key')
    if (df['date'] != df['date'].dt.normalize()).any():
        raise ValueError('Expected daily dates at midnight')
    if (df.groupby('athlete_id')['team'].nunique() != 1).any():
        raise ValueError('Athlete team changes require explicit handling')
    df = df.sort_values(['athlete_id','date']).reset_index(drop=True)
    if (df.groupby('athlete_id')['date'].diff().dropna() != pd.Timedelta(days=1)).any():
        raise ValueError('Non-consecutive athlete dates; cannot use row shifts as calendar lags')
    for m in METRICS:
        df[m] = pd.to_numeric(df[m], errors='raise').astype(float)
        if np.isinf(df[m]).any():
            raise ValueError(f'Infinite values in {m}')
    if (~df['fatigue'].dropna().isin([1,2,3,4,5])).any():
        raise ValueError('Fatigue target outside expected integer scores 1–5')
    if (df['daily_load'].dropna() < 0).any():
        raise ValueError('Negative daily load requires review')
    g = df.groupby('athlete_id', sort=False)
    data = {'athlete_id': df.athlete_id, 'team': df.team, 'feature_date': df.date,
            'target_date': df.date + pd.Timedelta(days=1), TARGET: g['fatigue'].shift(-1)}
    specs = {}
    def add(name, values, source, definition):
        data[name] = values
        specs[name] = {'source':source, 'definition':definition}
    for m in METRICS:
        add(f'{m}_t0', df[m], m, 'Recorded value on cutoff day t')
        add(f'{m}_t0_missing', df[m].isna().astype('int8'), m, '1 if cutoff day value is missing')
        for lag in LAGS:
            add(f'{m}_lag{lag}', g[m].shift(lag), m, f'Recorded value exactly {lag} calendar days before t')
        for w, minimum in WINDOWS.items():
            roll = g[m].rolling(w, min_periods=minimum)
            def aligned(x):
                return x.reset_index(level=0, drop=True).reindex(df.index)
            add(f'{m}_mean{w}', aligned(roll.mean()), m, f'Mean of observed values on t-{w-1} through t; min {minimum} observations')
            add(f'{m}_std{w}', aligned(roll.std()), m, f'Sample standard deviation on t-{w-1} through t; min {minimum} observations')
            count = g[m].rolling(w, min_periods=0).count()
            add(f'{m}_count{w}', aligned(count), m, f'Number of observed values on t-{w-1} through t')
            if m == 'daily_load':
                complete = g[m].rolling(w, min_periods=w).sum()
                add(f'{m}_sum{w}', aligned(complete), m, f'Sum on t-{w-1} through t, only if all {w} days are observed')
    return pd.DataFrame(data), specs


def chronological_split(frame):
    # Boundaries based on calendar span, not observed outcomes or their distribution.
    days = pd.date_range(frame['feature_date'].min()+pd.Timedelta(days=1), frame['feature_date'].max(), freq='D')
    if len(days) < 5:
        raise ValueError('At least five target calendar days required')
    val_start, test_start = days[int(len(days)*.6)], days[int(len(days)*.8)]
    if val_start >= test_start:
        raise ValueError('Invalid calendar split')
    labelled = frame.loc[frame[TARGET].notna()].copy()
    splits = {'train':labelled[labelled.target_date < val_start],
              'validation':labelled[(labelled.target_date >= val_start)&(labelled.target_date < test_start)],
              'test':labelled[labelled.target_date >= test_start]}
    if any(s.empty for s in splits.values()):
        raise ValueError('At least one chronological split has no observed targets')
    return splits, {'validation_start':val_start.date().isoformat(), 'test_start':test_start.date().isoformat()}
