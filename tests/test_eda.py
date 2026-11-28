import numpy as np
import pandas as pd
import pytest
from src.eda.analysis import SPORT, HEALTH, HISTORY, sports_tables, health_tables, who_tables, correlations
from src.eda.runner import generate


def sports():
    df=pd.DataFrame({'date':['2020-01-01','2020-01-02','2020-01-03','2020-01-01'],'athlete_id':['a','a','a','b'],'team':['TeamA']*3+['TeamB']})
    for col in SPORT: df[col]=[1.,2.,3.,np.nan]
    df['fatigue']=[1.,np.nan,3.,2.]
    return df


def health():
    df=pd.DataFrame({'SEQN':[1,2,3,4]})
    for col in HEALTH: df[col]=[1.,2.,3.,4.]
    df['age_years']=[10,25,30,65]
    for col in HISTORY: df[col]=[1.,1.,np.nan,0.]
    return df


def who():
    return pd.DataFrame({'indicator_code':['X','X'],'country_code':['MAR','MAR'],'year':[2020,2021],
      'dimension_1_type':['SEX']*2,'dimension_1':['BTSX']*2,'dimension_2_type':['AGE']*2,'dimension_2':['ADULT']*2,
      'prevalence':[20.,21.],'lower_bound':[18.,19.],'upper_bound':[22.,23.]})


def test_sports_coverage():
    t=sports_tables(sports())['team_summary'].set_index('team')
    assert t.loc['TeamA','fatigue_reports']==2
    assert t.loc['TeamA','fatigue_missing']==1
    assert t.loc['TeamA','mean_reported_fatigue']==2


def test_sports_duplicate_key():
    df=sports()
    with pytest.raises(ValueError): sports_tables(pd.concat([df,df.iloc[:1]]))


def test_pairwise_counts():
    c,n=correlations(sports(),['fatigue','mood'])
    assert n.loc['fatigue','mood']==2 and np.isnan(c.loc['fatigue','mood'])


def test_adult_known_denominator():
    t=health_tables(health())['condition_by_age']
    r=t[(t.age_group=='20–39')&(t.condition==HISTORY[0])].iloc[0]
    assert r.adult_sample_n==2 and r.known_n==1 and r.unweighted_sample_pct==100


def test_invalid_binary():
    df=health(); df.loc[1,HISTORY[0]]=7
    with pytest.raises(ValueError): health_tables(df)


def test_who_latest():
    t=who_tables(who())
    assert t['latest_estimates_by_dimension'].iloc[0].year==2021
    assert len(t['trends'])==2


def test_who_bounds():
    df=who(); df.loc[0,'upper_bound']=1
    with pytest.raises(ValueError): who_tables(df)


@pytest.mark.parametrize('source,fixture',[('soccermon',sports),('cdc',health),('who',who)])
def test_generate(source,fixture,tmp_path):
    report=generate(source,fixture(),tmp_path/source)
    assert report['input_rows']==len(fixture())
    assert any(p.endswith('.csv') for p in report['files'])
    assert any(p.endswith(('.html','.png')) for p in report['files'])
