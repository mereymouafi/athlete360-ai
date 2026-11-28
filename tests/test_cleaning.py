import json
import pandas as pd
import pytest
from src.cleaning import cdc_cleaner as cdc, soccermon_cleaner as sm, who_cleaner as who, runner
from src.cleaning.utils import require_key


def test_reshape_preserves_missing():
    df=pd.DataFrame({'Fatigue Data':['2020-01-01','2020-01-02'],'TeamA-a':[3,None],'TeamB-b':[5,2]})
    out=sm.reshape(df,'Fatigue Data','fatigue')
    assert len(out)==4 and out.fatigue.isna().sum()==1
    assert not out.duplicated(['date','athlete_id']).any()


def test_reshape_duplicate_date_fails():
    df=pd.DataFrame({'Date':['2020-01-01']*2,'TeamA-a':[1,2]})
    with pytest.raises(ValueError): sm.reshape(df,'Date','fatigue')


def test_cdc_binary_and_unknown():
    df=pd.DataFrame({'SEQN':[1,2,3],'BPQ020':[1,2,9],'BPQ080':[2,7,1]})
    out,audit=cdc.clean_table(df,'BPQ_J')
    assert out.high_bp_history.iloc[:2].tolist()==[1,0]
    assert pd.isna(out.high_bp_history.iloc[2]) and audit['BPQ020']==1


def test_cdc_duplicate_key_fails():
    with pytest.raises(ValueError): cdc.clean_table(pd.DataFrame({'SEQN':[1,1],'LBXTC':[150,160]}),'TCHOL_J')


def test_cdc_day_codes():
    df=pd.DataFrame({'SEQN':[1,2],**{c:[1,1] for c in cdc.SPEC['PAQ_J']}})
    df['PAQ610']=[7,99]; df['PAD615']=[30,9999]; df['PAD680']=[5.397605346934028e-79,60]
    out,_=cdc.clean_table(df,'PAQ_J')
    assert out.vigorous_work_days.iloc[0]==7 and pd.isna(out.vigorous_work_days.iloc[1])
    assert pd.isna(out.vigorous_work_minutes.iloc[1]) and out.sedentary_minutes.iloc[0]==0


def who_frame():
    return pd.DataFrame({'Id':[1],'IndicatorCode':['X'],'SpatialDim':['MAR'],'TimeDim':[2022], 'Dim1Type':['SEX'],'Dim1':['BTSX'],'Dim2Type':['AGEGROUP'],'Dim2':['ADULT'],'NumericValue':[25.],'Low':[20.],'High':[30.],'Date':['2024-01-01']})


def test_who_keeps_bounds():
    assert who.clean_indicator(who_frame()).lower_bound.iloc[0]==20


def test_who_invalid_bounds():
    df=who_frame(); df['Low']=40
    with pytest.raises(ValueError): who.clean_indicator(df)


def test_runner_failure(tmp_path):
    assert runner.run('cdc',raw=tmp_path/'raw',reports=tmp_path/'reports',processed=tmp_path/'processed')==1
    report=json.loads((tmp_path/'reports/cleaning/cleaning_summary.json').read_text())
    assert report['failed']==1


def test_runner_success_mock_writer(tmp_path,monkeypatch):
    monkeypatch.setattr(who,'clean',lambda raw:({'example':pd.DataFrame({'x':[1,2]})},{'notes':[]}))
    monkeypatch.setattr(runner,'write_parquet',lambda df,path:None)
    assert runner.run('who',raw=tmp_path,reports=tmp_path/'reports',processed=tmp_path/'processed')==0
    report=json.loads((tmp_path/'reports/cleaning/cleaning_summary.json').read_text())
    assert report['sources']['who']['outputs']['example']==2
