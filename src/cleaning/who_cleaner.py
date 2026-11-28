import json
import pandas as pd
from .utils import require_columns, require_key, numeric, describe

FIELDS = {'Id':'record_id','IndicatorCode':'indicator_code','SpatialDim':'country_code',
          'TimeDim':'year','Dim1Type':'dimension_1_type','Dim1':'dimension_1',
          'Dim2Type':'dimension_2_type','Dim2':'dimension_2','NumericValue':'prevalence',
          'Low':'lower_bound','High':'upper_bound','Date':'source_updated_at'}


def clean_indicator(df):
    require_columns(df,list(FIELDS))
    out = df[list(FIELDS)].rename(columns=FIELDS).copy()
    require_key(out,['record_id'])
    key = ['indicator_code','country_code','year','dimension_1','dimension_2']
    require_key(out,key)
    for c in ('prevalence','lower_bound','upper_bound'):
        out[c] = numeric(out[c])
        if not out[c].dropna().between(0,100).all():
            raise ValueError(f'Percentage outside 0-100: {c}')
    valid = out[['lower_bound','prevalence','upper_bound']].notna().all(axis=1)
    bad = valid & ((out.lower_bound>out.prevalence)|(out.prevalence>out.upper_bound))
    if bad.any():
        raise ValueError(f'{int(bad.sum())} inconsistent uncertainty bounds')
    return out


def clean(raw):
    tables={}; audits=[]
    for name in ('physical_inactivity','adult_obesity'):
        payload=json.loads((raw/'who'/f'{name}.json').read_text(encoding='utf-8-sig'))
        df=pd.DataFrame(payload['value'])
        # Only omit dimensions that are unused in this snapshot; fail if populated.
        for c in ('Dim3','Dim3Type','DataSourceDim','DataSourceDimType','Comments'):
            if c in df and df[c].notna().any():
                raise ValueError(f'Unexpected populated metadata {c}; review schema')
        out=clean_indicator(df)
        tables[name]=out
        audits.append({'input':name,'before':describe(df),'after':describe(out)})
    return tables, {'inputs':audits,'notes':['Keep age/sex dimension codes and uncertainty bounds; no averaging across dimensions.', 'Population estimates, not patient observations.']}
