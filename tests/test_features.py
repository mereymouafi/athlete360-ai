import json
import numpy as np
import pandas as pd
import pytest
from src.features.build import METRICS, TARGET, META, build, chronological_split
from src.features.runner import generate


def sample():
    rows=[]
    for a,team in [('a','TeamA'),('b','TeamB')]:
        for i,d in enumerate(pd.date_range('2020-01-01',periods=40)):
            rows.append(dict(date=d,athlete_id=a,team=team,**{m:(i%5+1 if m!='daily_load' else i*10) for m in METRICS}))
    return pd.DataFrame(rows)


def test_exact_target_and_lag():
    f,_=build(sample()); a=f[f.athlete_id=='a'].reset_index(drop=True)
    assert a.loc[3,TARGET]==5 and a.loc[3,'fatigue_lag3']==1
    assert pd.isna(a.iloc[-1][TARGET])


def test_future_perturbation_does_not_change_features():
    df=sample(); a,s=build(df)
    df.loc[df.date>='2020-01-20','daily_load']=99999
    df.loc[df.date>='2020-01-20','fatigue']=5
    b,_=build(df); mask=a.feature_date<'2020-01-20'
    pd.testing.assert_frame_equal(a.loc[mask,list(s)],b.loc[mask,list(s)])


def test_missing_and_zero_preserved():
    df=sample(); df.loc[1,'fatigue']=np.nan; df.loc[2,'daily_load']=np.nan
    f,_=build(df)
    assert pd.isna(f.loc[0,TARGET]) and f.loc[1,'fatigue_t0_missing']==1
    assert f.loc[0,'daily_load_t0']==0 and pd.isna(f.loc[6,'daily_load_sum7'])
    assert f.loc[6,'daily_load_count7']==6


def test_rolling_is_backward_and_grouped():
    f,_=build(sample()); b=f[f.athlete_id=='b'].reset_index(drop=True)
    assert pd.isna(b.loc[0,'daily_load_lag1']) and b.loc[0,'daily_load_count7']==1
    assert b.loc[6,'daily_load_sum7']==210 and b.loc[6,'daily_load_mean7']==30


@pytest.mark.parametrize('case',['duplicate','gap','invalid_target'])
def test_invalid_data(case):
    df=sample()
    if case=='duplicate': df=pd.concat([df,df.iloc[:1]])
    if case=='gap': df=df.drop(index=3)
    if case=='invalid_target': df.loc[0,'fatigue']=99
    with pytest.raises(ValueError): build(df)


def test_chronological_splits():
    f,s=build(sample()); parts,b=chronological_split(f)
    assert parts['train'].target_date.max()<parts['validation'].target_date.min()
    assert parts['validation'].target_date.max()<parts['test'].target_date.min()
    assert sum(map(len,parts.values()))==78
    assert not set(META+[TARGET]) & set(s)


def test_export_and_manifest(tmp_path):
    out=tmp_path/'run'; result=generate(sample(),out)
    manifest=json.loads((out/'feature_manifest.json').read_text())
    assert result['labelled_rows']==78
    assert len(manifest['feature_columns'])==result['feature_count']
    for name in ('train','validation','test'):
        df=pd.read_csv(out/f'{name}.csv')
        assert len(df)==result['splits'][name]['rows']
        assert not df[TARGET].isna().any()
