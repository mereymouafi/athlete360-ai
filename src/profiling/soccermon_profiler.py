"""Inspect the 19 known SoccerMon files, preserving their original layouts."""
import re
import pandas as pd
from .utils import profile_frame, json_frame

FILES = {
    'game-performance': ['game-performance.csv'], 'illness': ['illness.csv'], 'injury': ['injury.csv'],
    'training-load': ['acwr.csv', 'atl.csv', 'ctl28.csv', 'ctl42.csv', 'daily_load.csv', 'monotony.csv', 'session.json', 'strain.csv', 'weekly_load.csv'],
    'wellness': ['fatigue.csv', 'mood.csv', 'readiness.csv', 'sleep_duration.csv', 'sleep_quality.csv', 'soreness.csv', 'stress.csv']}


def paths(raw):
    root = raw / 'soccermon' / 'extracted' / 'subjective'
    return [root / folder / name for folder, names in FILES.items() for name in names]


def inspect(path):
    if path.suffix.lower() == '.csv':
        df = pd.read_csv(path, sep=None, engine='python', encoding='utf-8-sig')
        layout = {'layout': 'csv_as_stored'}
    else:
        df, layout = json_frame(path)
    result = profile_frame(df)
    result['layout'] = layout
    # Candidate column names only; no assumed join or date interpretation.
    ids = [str(c) for c in df if str(c).lower().replace('_','') in ('athleteid','playerid','userid','participantid','athlete','player','id')]
    dates = [str(c) for c in df if any(t in str(c).lower() for t in ('date','timestamp','time'))]
    result['candidate_identifier_columns'] = ids
    result['candidate_date_columns'] = dates
    # Only parse ISO-like date strings to avoid interpreting numeric IDs or durations as dates.
    ranges = {}
    for col in dates:
        series = df[col].dropna().astype(str)
        matches = series[series.str.match(r'^\d{4}-\d{2}-\d{2}(?:$|[T ])')]
        parsed = pd.to_datetime(matches, errors='coerce', utc=True).dropna()
        if len(parsed):
            ranges[col] = {'min': parsed.min().isoformat(), 'max': parsed.max().isoformat(), 'parsed_count': int(len(parsed))}
    result['iso_date_ranges'] = ranges
    headers = [str(c) for c in df if re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(c))]
    if headers:
        result['date_like_headers'] = {'count': len(headers), 'first': min(headers), 'last': max(headers)}
    result['notes'] = ['Rows are as stored, not necessarily one athlete-day per row. Wide tables and nested sessions may require reshaping.',
                       'Confirm identifiers, date alignment, score direction and units against source documentation.']
    return result
