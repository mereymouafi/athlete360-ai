import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.ensemble import RandomForestRegressor
from app import api, service

client=TestClient(api.app)

def bundle():
    X=pd.DataFrame({'fatigue_t0':[1.,2.,3.,4.,5.]})
    model=RandomForestRegressor(n_estimators=3,random_state=42).fit(X,X.fatigue_t0)
    return {'model_name':'random_forest','pipeline':model,'feature_columns':['fatigue_t0'],'target':'target_fatigue','range':[1,5]}

def test_health():
    assert client.get('/health').json()=={'status':'ok'}

def test_predict(monkeypatch):
    monkeypatch.setattr(api,'load_bundle',bundle)
    r=client.post('/predict',json={'features':{'fatigue_t0':3}})
    assert r.status_code==200 and 1<=r.json()['predicted_score']<=5

def test_invalid_schema(monkeypatch):
    monkeypatch.setattr(api,'load_bundle',bundle)
    assert client.post('/predict',json={'features':{'wrong':3}}).status_code==422

def test_persistence_missing():
    b={'family':'persistence','baseline_median':3,'feature_columns':['fatigue_t0']}
    assert service.predict(b,{'fatigue_t0':None})['predicted_score']==3

def test_ordinal_monotonic():
    b={'family':'ordinal_hgb','model':[.8,.9,.2,.3],'feature_columns':['x']}
    assert service.predict(b,{'x':1})['predicted_score']==pytest.approx(3.)

def test_replay(monkeypatch):
    monkeypatch.setattr(service,'replay_data',lambda cols:pd.DataFrame({'fatigue_t0':[3.]}))
    assert 1<=service.replay(bundle(),0)['predicted_score']<=5
    with pytest.raises(ValueError): service.replay(bundle(),1)

def test_who_filter(monkeypatch):
    monkeypatch.setattr(api,'query',lambda sql,params: [{'indicator':params['indicator']}])
    assert client.get('/who/series',params={'indicator':'NCD_PAA'}).json()==[{'indicator':'NCD_PAA'}]
    assert client.get('/who/series',params={'indicator':'bad'}).status_code==422
