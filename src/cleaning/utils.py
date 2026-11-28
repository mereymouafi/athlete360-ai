import pandas as pd
import numpy as np


def require_columns(df, columns):
    absent = set(columns) - set(df.columns)
    if absent:
        raise ValueError(f'Missing columns: {sorted(absent)}')


def require_key(df, columns):
    require_columns(df, columns)
    if df[columns].isna().any().any() or df.duplicated(columns).any():
        raise ValueError(f'Null or duplicate key: {columns}')


def numeric(series):
    result = pd.to_numeric(series, errors='raise')
    if np.isinf(result.dropna()).any():
        raise ValueError(f'Infinite values in {series.name}')
    return result


def describe(df):
    return {'rows': len(df), 'columns': len(df.columns),
            'missing_by_column': {str(k): int(v) for k,v in df.isna().sum().items()},
            'duplicate_rows': int(df.duplicated().sum())}


def write_parquet(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.parquet.part')
    try:
        df.to_parquet(temp, index=False, engine='pyarrow')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
