"""Pure, testable descriptive analysis. No imputation or inferential claims."""
import numpy as np
import pandas as pd
from src.warehouse.model import WELLNESS, TRAINING, WHO_KEY

SPORT = [*WELLNESS, *TRAINING]
HEALTH = ['age_years','bmi','total_cholesterol_mg_dl','systolic_mean_available',
          'diastolic_mean_available','sedentary_minutes']
HISTORY = ['coronary_heart_disease_history','heart_attack_history','heart_failure_history',
           'angina_history','stroke_history','high_bp_history']


def numeric_frame(df, cols):
    out = df[cols].apply(pd.to_numeric, errors='raise').astype(float)
    if np.isinf(out.to_numpy()).any():
        raise ValueError('Unexpected infinite measurement')
    return out


def describe(df, cols):
    x = numeric_frame(df, cols)
    out = x.describe().T.rename(columns={'count':'observed_n','50%':'median'})
    out['missing_n'] = x.isna().sum()
    out['missing_pct'] = x.isna().mean()*100
    return out.rename_axis('variable').reset_index()


def correlations(df, cols):
    x = numeric_frame(df, cols)
    observed = x.notna().astype('int64')
    counts = observed.T @ observed
    corr = x.corr(method='spearman', min_periods=3)
    return corr, counts


def sports_tables(df):
    df = df.copy()
    df['date'] = pd.to_datetime(df.date, errors='raise')
    if df[['date','athlete_id','team']].isna().any().any() or df.duplicated(['date','athlete_id']).any():
        raise ValueError('Invalid athlete-day keys')
    df[SPORT] = numeric_frame(df, SPORT)
    def aggregate(group):
        r = group.agg(slots=('fatigue','size'), athletes=('athlete_id','nunique'),
                      fatigue_reports=('fatigue','count'), mean_reported_fatigue=('fatigue','mean'),
                      sleep_reports=('sleep_duration','count'), mean_reported_sleep=('sleep_duration','mean'),
                      load_observations=('daily_load','count'), mean_recorded_load=('daily_load','mean')).reset_index()
        r['fatigue_missing'] = r.slots-r.fatigue_reports
        r['fatigue_coverage_pct'] = 100*r.fatigue_reports/r.slots
        return r
    teams = aggregate(df.groupby('team', sort=True))
    df['month'] = df.date.dt.to_period('M').astype(str)
    monthly = aggregate(df.groupby(['month','team'], sort=True))
    counts = (df.groupby(['team','fatigue'], dropna=False).size().rename('slots').reset_index())
    athlete = df.groupby(['team','athlete_id']).fatigue.agg(['size','count','mean']).reset_index()
    athlete['coverage'] = athlete['count']/athlete['size']*100
    # Equal-weight athlete summaries, with no individual identifiers exported.
    equal = athlete.groupby('team').agg(athletes_with_reports=('mean','count'),
        mean_of_athlete_means=('mean','mean'), median_athlete_coverage_pct=('coverage','median')).reset_index()
    corr, n = correlations(df, SPORT)
    return {'team_summary':teams,'monthly_trends':monthly,'fatigue_distribution':counts,
            'athlete_weighted_summary':equal,'descriptive_statistics':describe(df,SPORT),
            'spearman_correlations':corr,'pairwise_counts':n}


def health_tables(df):
    df = df.copy()
    if df.SEQN.isna().any() or df.SEQN.duplicated().any():
        raise ValueError('Invalid participant keys')
    df[HEALTH] = numeric_frame(df,HEALTH)
    adults = df.loc[df.age_years.ge(20)].copy()
    if adults.empty: raise ValueError('No adults aged 20+ in CDC data')
    adults['age_group'] = pd.cut(adults.age_years,[20,40,60,np.inf],right=False,labels=['20–39','40–59','60+'])
    rows=[]
    for group, subset in adults.groupby('age_group', observed=True):
        for var in HISTORY:
            x = pd.to_numeric(subset[var], errors='raise')
            if not x.dropna().isin([0,1]).all(): raise ValueError(f'Unexpected binary code: {var}')
            known=int(x.count()); yes=int(x.eq(1).sum())
            rows.append({'age_group':str(group),'condition':var,'adult_sample_n':len(subset),
                'known_n':known,'yes_n':yes,'unknown_n':len(subset)-known,
                'unweighted_sample_pct':100*yes/known if known else np.nan})
    corr,n = correlations(adults,HEALTH)
    return {'descriptive_statistics':describe(adults,HEALTH),'condition_by_age':pd.DataFrame(rows),
            'spearman_correlations':corr,'pairwise_counts':n,
            'sample_scope':pd.DataFrame([{'all_participants':len(df),'adult_sample_n':len(adults),
            'excluded_under_20_or_age_missing':len(df)-len(adults)}])}


def who_tables(df):
    df=df.copy()
    keys=list(WHO_KEY)
    if df[keys].isna().any().any() or df.duplicated(keys).any(): raise ValueError('Invalid WHO dimension keys')
    if not (df.lower_bound.between(0,100)&df.upper_bound.between(0,100)&
            df.prevalence.ge(df.lower_bound)&df.prevalence.le(df.upper_bound)).all():
        raise ValueError('Invalid WHO uncertainty bounds')
    # Keep exact dimension codes and types. Never average across ages or sexes.
    dims=['indicator_code','country_code','dimension_1_type','dimension_1','dimension_2_type','dimension_2']
    series=df.sort_values(dims+['year']).reset_index(drop=True)
    coverage=series.groupby(dims,dropna=False).agg(first_year=('year','min'),last_year=('year','max'),observations=('year','size')).reset_index()
    latest=series.groupby(dims,dropna=False).tail(1).reset_index(drop=True)
    return {'trends':series[dims+['year','prevalence','lower_bound','upper_bound']],
            'series_coverage':coverage,'latest_estimates_by_dimension':latest[dims+['year','prevalence','lower_bound','upper_bound']]}
