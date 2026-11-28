import pandas as pd
from .utils import require_columns, require_key, numeric, describe

SPEC = {
 'DEMO_J': {'RIDAGEYR':'age_years','RIAGENDR':'sex_code','WTINT2YR':'WTINT2YR','WTMEC2YR':'WTMEC2YR','SDMVSTRA':'SDMVSTRA','SDMVPSU':'SDMVPSU'},
 'PAQ_J': {'PAQ605':'vigorous_work','PAQ610':'vigorous_work_days','PAD615':'vigorous_work_minutes','PAQ620':'moderate_work','PAQ625':'moderate_work_days','PAD630':'moderate_work_minutes','PAQ635':'walk_bike_transport','PAQ640':'transport_days','PAD645':'transport_minutes','PAQ650':'vigorous_recreation','PAQ655':'vigorous_recreation_days','PAD660':'vigorous_recreation_minutes','PAQ665':'moderate_recreation','PAQ670':'moderate_recreation_days','PAD675':'moderate_recreation_minutes','PAD680':'sedentary_minutes'},
 'BPX_J': {f'BPX{k}{i}':f'{name}_{i}' for k,name in [('SY','systolic'),('DI','diastolic')] for i in range(1,5)},
 'BPQ_J': {'BPQ020':'high_bp_history','BPQ080':'high_cholesterol_history'},
 'BMX_J': {'BMXBMI':'bmi','BMXWT':'weight_kg','BMXHT':'height_cm','BMXWAIST':'waist_cm'},
 'TCHOL_J': {'LBXTC':'total_cholesterol_mg_dl'},
 'MCQ_J': {'MCQ160B':'heart_failure_history','MCQ160C':'coronary_heart_disease_history','MCQ160D':'angina_history','MCQ160E':'heart_attack_history','MCQ160F':'stroke_history'},
 'SMQ_J': {'SMQ020':'smoked_100_cigarettes','SMQ040':'smoking_now_code'},
 'DIQ_J': {'DIQ010':'diabetes_code'}
}
YES_NO = {'PAQ605','PAQ620','PAQ635','PAQ650','PAQ665','BPQ020','BPQ080','SMQ020','MCQ160B','MCQ160C','MCQ160D','MCQ160E','MCQ160F'}
DAY_CODES = {'PAQ610','PAQ625','PAQ640','PAQ655','PAQ670'}
MIN_CODES = {'PAD615','PAD630','PAD645','PAD660','PAD675','PAD680'}


def clean_table(df, name):
    spec = SPEC[name]
    require_columns(df,['SEQN',*spec])
    out = df[['SEQN',*spec]].copy()
    require_key(out,['SEQN'])
    if ((out.SEQN % 1)!=0).any():
        raise ValueError('Noninteger participant identifiers')
    out['SEQN'] = out.SEQN.astype('int64')
    recoded = {}
    for c in spec:
        s = numeric(out[c])
        # XPORT may represent numeric zero as a tiny positive float.
        tiny = s.ne(0) & s.abs().lt(1e-20)
        if tiny.any():
            recoded[c+'_xport_near_zero'] = int(tiny.sum())
            s = s.mask(tiny,0)
        if c in YES_NO or c in DAY_CODES or c in {'DIQ010','SMQ040'}:
            bad = s.isin([7,9]) if c not in DAY_CODES else s.isin([77,99])
            recoded[c] = int(bad.sum())
            s = s.mask(bad)
        elif c in MIN_CODES:
            bad = s.isin([7777,9999]); recoded[c] = int(bad.sum()); s = s.mask(bad)
        if c in YES_NO:
            if not s.dropna().isin([1,2]).all():
                raise ValueError(f'Unexpected response code in {c}')
            s = s.map({1:1,2:0}).astype('Int8')
        if c in DAY_CODES and not s.dropna().between(1,7).all():
            raise ValueError(f'Invalid days per week in {c}')
        out[c] = s
    return out.rename(columns=spec), recoded


def clean(raw):
    root = raw/'cdc/2017-2018'
    merged = None; audits = []
    for name in SPEC:
        # pandas XPORT support; preserve original source files.
        df = pd.read_sas(root/f'{name}.xpt',format='xport')
        out, recoded = clean_table(df,name)
        audits.append({'input':name,'before':describe(df),'after':describe(out),'special_codes_to_missing':recoded})
        if merged is None:
            merged = out
        else:
            if not out.SEQN.isin(merged.SEQN).all():
                raise ValueError(f'{name} contains identifiers outside DEMO_J')
            merged = merged.merge(out,on='SEQN',how='left',validate='one_to_one')
    require_key(merged,['SEQN'])
    for prefix in ('systolic','diastolic'):
        cols = [f'{prefix}_{i}' for i in range(1,5)]
        merged[f'{prefix}_mean_available'] = merged[cols].mean(axis=1)
        merged[f'{prefix}_measurement_count'] = merged[cols].notna().sum(axis=1)
    return {'participants':merged}, {'inputs':audits,'notes':[
        'All demographic participants retained; no eligibility filter or imputation.',
        'Binary questionnaire fields: 1=yes, 0=no, missing=unknown/not asked; diabetes and current smoking retain original codes.',
        'Blood pressure means are exploratory averages of available readings, not a clinical protocol.',
        'Survey weights, strata and PSU retained; use proper survey design and eligible population in inference.',
        'Cross-sectional self-reported history is not a future disease outcome.']}
