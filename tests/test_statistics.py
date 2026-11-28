import numpy as np
import pandas as pd
import pytest
from src.statistics.analysis import wilson, boot_difference, previous_day, within_slope, sports, cdc, who


def test_wilson_known():
    assert wilson(5,1687)==pytest.approx((.001266, .006919),abs=.00002)
    assert wilson(0,10)[0]==pytest.approx(0)


def test_wilson_invalid():
    with pytest.raises(ValueError): wilson(2,1)


def test_bootstrap_fixed_and_reproducible():
    assert boot_difference([3,3],[2,2])==(1.,1.,1.)
    assert boot_difference([1,2,3],[2,3,4])==boot_difference([1,2,3],[2,3,4])


def test_exact_calendar_lag():
    df=pd.DataFrame({'athlete_id':['a','a','a','b'],'date':pd.to_datetime(['2020-01-01','2020-01-02','2020-01-04','2020-01-02']),'daily_load':[1.,2.,4.,8.]})
    lag=previous_day(df,'daily_load').previous_day_daily_load
    assert lag.iloc[1]==1
    assert lag.iloc[[0,2,3]].isna().all()


def test_within_slope_removes_athlete_offsets():
    df=pd.DataFrame({'athlete_id':['a']*3+['b']*3,'x':[1,2,3,2,3,4],'fatigue':[2,4,6,14,16,18]})
    r=within_slope(df,'x')
    assert r['slope']==pytest.approx(2)
    assert r['lower_95']==pytest.approx(2)
    assert r['athletes']==2


def test_sports_missing_and_cluster_counts():
    df=pd.DataFrame([dict(athlete_id=f'a{i}',team='A' if i<2 else 'B',date=pd.Timestamp('2020-01-01')+pd.Timedelta(days=j),fatigue=np.nan if j==0 else 1+j,sleep_duration=6+j,daily_load=j*100) for i in range(4) for j in range(4)])
    r=sports(df)
    assert r['team_cluster_bootstrap'].iloc[0].mean_1==75
    assert r['within_athlete_slopes'].athletes.tolist()==[4,4]


def test_cdc_excludes_unknown_and_children():
    df=pd.DataFrame([dict(SEQN=i*100+j,age_years=age,coronary_heart_disease_history=(np.nan if j==0 else int(j<=i+4))) for i,age in enumerate([25,45,65]) for j in range(30)]+[dict(SEQN=400,age_years=12,coronary_heart_disease_history=0)])
    r=cdc(df); tab=r['chd_age_wilson_reference']; assert tab.known_n.tolist()==[29]*3
    assert tab.yes_n.tolist()==[4,5,6]
    assert not bool(r['chd_age_chi_square_reference'].iloc[0].design_adjusted)


def test_cdc_invalid_code():
    with pytest.raises(ValueError,match='code'):
        cdc(pd.DataFrame({'SEQN':[1],'age_years':[50],'coronary_heart_disease_history':[7]}))


def test_who_preserves_exact_dimensions():
    df=pd.DataFrame([dict(indicator_code='X',country_code='MAR',dimension_1_type='SEX',dimension_1=sex,dimension_2_type='AGE',dimension_2='ADULT',year=y,prevalence=v,lower_bound=v-1,upper_bound=v+1) for sex in ['F','M'] for y,v in [(2000,10),(2020,15)]])
    r=who(df)['endpoint_changes_by_exact_dimension']
    assert len(r)==2 and r.change_percentage_points.tolist()==[5,5]
    assert r.last_upper.tolist()==[16,16]
