"""Non-destructive, JSON-safe profiling helpers."""
import json
import math
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd


def native(value):
    if isinstance(value, np.generic):
        return native(value.item())
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode('utf-8', errors='replace')
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is pd.NA or value is pd.NaT:
        return None
    return value


def stable(value):
    """Make nested cells hashable for duplicate/cardinality inspection."""
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True, default=str, ensure_ascii=False)
    return value


def profile_frame(df):
    rows, cols = df.shape
    result = {'rows': rows, 'columns': cols, 'column_names': list(map(str, df.columns)),
              'empty': rows == 0, 'duplicate_rows': 0, 'fields': {}}
    comparable = df.copy()
    for col in df.columns:
        s = df[col]
        h = s.map(stable) if s.dtype == 'object' else s
        comparable[col] = h
        missing = int(s.isna().sum())
        item = {'dtype': str(s.dtype), 'missing': missing,
                'missing_pct': round(100 * missing / rows, 2) if rows else None,
                'unique_non_null': int(h.nunique(dropna=True))}
        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            finite = pd.to_numeric(s, errors='coerce').replace([np.inf, -np.inf], np.nan).dropna()
            item['infinite_values'] = int(np.isinf(pd.to_numeric(s, errors='coerce').to_numpy(dtype=float, na_value=np.nan)).sum())
            if not finite.empty:
                item['numeric_summary'] = {k: native(v) for k, v in {
                    'min': finite.min(), 'q1': finite.quantile(.25), 'median': finite.median(),
                    'mean': finite.mean(), 'q3': finite.quantile(.75), 'max': finite.max(),
                    'std': finite.std()}.items()}
                q1, q3 = finite.quantile([.25, .75]); iqr = q3 - q1
                item['iqr_outlier_candidates'] = int(((finite < q1 - 1.5*iqr) | (finite > q3 + 1.5*iqr)).sum()) if iqr > 0 else None
        # No raw sample values or identifiers in the report.
        result['fields'][str(col)] = item
    if cols:
        result['duplicate_rows'] = int(comparable.duplicated().sum())
    result['total_missing_cells'] = int(df.isna().sum().sum())
    result['missing_cells_pct'] = round(100 * result['total_missing_cells'] / (rows*cols), 2) if rows*cols else None
    return result


def key_summary(df, columns):
    if not columns or not all(c in df.columns for c in columns):
        return None
    keys = df[columns]
    complete = keys.dropna()
    return {'columns': columns, 'rows_with_missing_key': int(keys.isna().any(axis=1).sum()),
            'unique_complete_keys': int(len(complete.drop_duplicates())),
            'duplicate_complete_keys': int(complete.duplicated().sum())}


def json_frame(path):
    """Profile JSON records without guessing unknown nested schemas."""
    obj = json.loads(path.read_text(encoding='utf-8-sig'))
    if isinstance(obj, list) and all(isinstance(x, dict) for x in obj):
        return pd.json_normalize(obj), {'layout': 'list_of_objects'}
    if isinstance(obj, dict):
        for key in ('value', 'records', 'data', 'sessions'):
            v = obj.get(key)
            if isinstance(v, list) and all(isinstance(x, dict) for x in v):
                return pd.json_normalize(v), {'layout': 'object_with_record_list', 'record_key': key}
        if obj and all(isinstance(v, dict) for v in obj.values()):
            # Preserve map keys as a column, do not assume they are athlete IDs.
            frame = pd.DataFrame.from_dict(obj, orient='index').reset_index(names='source_map_key')
            return frame, {'layout': 'object_map', 'warning': 'Rows are top-level map entries, not necessarily individual sessions.'}
        return pd.json_normalize([obj]), {'layout': 'single_object', 'warning': 'Nested arrays remain cells; row count is not a session count.'}
    raise ValueError('Unsupported JSON layout; inspect source structure manually')
