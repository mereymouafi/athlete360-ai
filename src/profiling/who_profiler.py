"""Profile WHO aggregate indicators without pooling populations."""
from .utils import json_frame, profile_frame, key_summary


def paths(raw):
    return [raw / 'who' / name for name in ('physical_inactivity.json', 'adult_obesity.json')]


def inspect(path):
    df, layout = json_frame(path)
    if layout.get('record_key') != 'value':
        raise ValueError('Expected WHO value record list')
    result = profile_frame(df)
    result['layout'] = layout
    if 'SpatialDim' in df:
        result['countries'] = sorted(df['SpatialDim'].dropna().astype(str).unique().tolist())
    if 'TimeDim' in df:
        years = df['TimeDim'].dropna().astype(str).unique().tolist()
        result['years'] = sorted(years)
    dims = [c for c in df if c.endswith('Dim') or c in ('IndicatorCode', 'Dim1', 'Dim2', 'Dim3')]
    result['candidate_dimension_key'] = key_summary(df, dims)
    result['notes'] = ['Records are aggregate estimates, not individual patients.',
                       'Confirm indicator units, sex/age dimensions, uncertainty bounds and definitions before comparisons.']
    return result
