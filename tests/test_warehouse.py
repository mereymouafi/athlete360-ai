import json
import pandas as pd
import pytest
from sqlalchemy import types
from src.warehouse.model import TABLES, VIEWS, WELLNESS, TRAINING, WHO_REQUIRED
from src.warehouse.runner import prepare, sql_types, database_url, load_inputs, run


def athlete():
    return pd.DataFrame({'date':['2020-01-01','2020-01-02'],'athlete_id':['TeamA-a']*2,'team':['TeamA']*2,**{k:[1.,None] for k in (*WELLNESS,*TRAINING)}})


def test_daily_preserves_missing_and_date():
    d=prepare(athlete(),TABLES['soccermon']['athlete_daily'])
    assert d.fatigue.isna().sum()==1 and d.date.iloc[0].isoformat()=='2020-01-01'
    assert isinstance(sql_types(d)['date'],types.Date)


def test_duplicate_daily_rejected():
    d=athlete(); d.loc[1,'date']=d.loc[0,'date']
    with pytest.raises(ValueError): prepare(d,TABLES['soccermon']['athlete_daily'])


def test_wrong_team_rejected():
    d=athlete(); d['team']='TeamB'
    with pytest.raises(ValueError): prepare(d,TABLES['soccermon']['athlete_daily'])


def test_events_keep_duplicates():
    spec=TABLES['soccermon']['injury']
    d=pd.DataFrame({c:['x','x'] for c in spec.required})
    out=prepare(d,spec); assert out.source_row_id.tolist()==[1,2] and len(out)==2


def test_who_bad_bounds():
    d=pd.DataFrame({c:[1] for c in WHO_REQUIRED}); d['lower_bound']=2
    with pytest.raises(ValueError): prepare(d,TABLES['who']['adult_obesity'])


def test_db_url_keeps_special_chars(monkeypatch):
    monkeypatch.setenv('ATHLETE360_DB_PASSWORD','abc@:/#')
    u=database_url(); assert u.password=='abc@:/#' and u.port==55432 and 'abc' not in str(u)


def test_missing_password(monkeypatch):
    monkeypatch.delenv('ATHLETE360_DB_PASSWORD',raising=False)
    with pytest.raises(ValueError): database_url()


def test_failed_cleaning_report(tmp_path):
    p=tmp_path/'cleaning'; p.mkdir(); (p/'cdc_cleaning.json').write_text('{"status":"failed"}')
    with pytest.raises(ValueError): load_inputs('cdc',tmp_path,tmp_path)


def test_count_mismatch(tmp_path,monkeypatch):
    p=tmp_path/'cleaning'; p.mkdir(); (p/'cdc_cleaning.json').write_text(json.dumps({'status':'cleaned','outputs':{'participants':{'rows':2}}}))
    monkeypatch.setattr(pd,'read_parquet',lambda p:pd.DataFrame({'SEQN':[1]}))
    with pytest.raises(ValueError,match='count differs'): load_inputs('cdc',tmp_path,tmp_path)


def test_failure_report(tmp_path):
    assert run('cdc',tmp_path,tmp_path)==1
    r=json.loads((tmp_path/'warehouse/warehouse_summary.json').read_text()); assert r['status']=='failed' and not r['sources']


def test_contract_counts():
    assert sum(map(len,TABLES.values()))==8 and sum(map(len,VIEWS.values()))==12
