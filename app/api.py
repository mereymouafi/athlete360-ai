import os
import logging
from functools import lru_cache
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text, URL
from .service import load_bundle, model_name, columns, predict, replay, replay_data

log = logging.getLogger('athlete360')
app = FastAPI(title='Athlete360 AI', version='0.1.0', description='Local research prototype; sources are separate populations.')

@lru_cache(maxsize=1)
def engine():
    url = URL.create('postgresql+psycopg', username='athlete360', password=os.environ['ATHLETE360_DB_PASSWORD'], host=os.getenv('ATHLETE360_DB_HOST','127.0.0.1'), port=int(os.getenv('ATHLETE360_DB_PORT','55432')), database='athlete360')
    return create_engine(url, pool_pre_ping=True, connect_args={'connect_timeout':5})

def query(sql, params=None):
    try:
        with engine().connect() as conn:
            return [dict(r) for r in conn.execute(text(sql), params or {}).mappings()]
    except Exception:
        log.error('Warehouse query unavailable')
        raise HTTPException(503, 'Warehouse unavailable. Check Docker, credentials and warehouse loading.')

@app.get('/health')
def health():
    return {'status':'ok'}

@app.get('/sports/monthly')
def sports():
    return query("""SELECT team, to_char(date_trunc('month',date),'YYYY-MM') AS month,
       COUNT(*) AS slots, COUNT(fatigue) AS reported,
       AVG(fatigue) AS mean_fatigue, AVG(sleep_duration) AS mean_sleep,
       AVG(daily_load) AS mean_recorded_load
       FROM sports.athlete_daily GROUP BY 1,2 ORDER BY 1,2""")

@app.get('/health/chd-by-age')
def chd():
    return query("""SELECT CASE WHEN age_years < 40 THEN '20-39' WHEN age_years < 60 THEN '40-59' ELSE '60+' END AS age_group,
        COUNT(coronary_heart_disease_history) AS known,
        SUM(CASE WHEN coronary_heart_disease_history=1 THEN 1 ELSE 0 END) AS yes
        FROM health.participants WHERE age_years >=20 GROUP BY 1 ORDER BY 1""")

@app.get('/who/series')
def who(indicator: str = Query(pattern='^(NCD_PAA|NCD_BMI_30A)$')):
    return query("""SELECT country_code,year,dimension_1_type,dimension_1,dimension_2_type,dimension_2,prevalence,lower_bound,upper_bound
        FROM public_health.fact_prevalence WHERE indicator_code=:indicator ORDER BY country_code,year""", {'indicator':indicator})

class PredictionInput(BaseModel):
    features: dict[str, float | None] = Field(max_length=200)

@app.get('/model')
def model():
    try:
        b=load_bundle()
        return {'name':model_name(b), 'feature_count':len(columns(b)), 'feature_columns':columns(b)}
    except Exception:
        log.error('Model unavailable')
        raise HTTPException(503,'Trusted model artifact unavailable or incompatible.')

@app.post('/predict')
def prediction(body: PredictionInput):
    try:
        b=load_bundle()
    except Exception:
        raise HTTPException(503,'Trusted model artifact unavailable or incompatible.')
    try:
        return predict(b,body.features)
    except ValueError:
        raise HTTPException(422,'Feature schema or values invalid.')
    except Exception:
        log.error('Inference failed')
        raise HTTPException(503,'Inference failed; check model dependencies.')

@app.get('/replay/count')
def count():
    try:
        return {'rows':len(replay_data(tuple(columns(load_bundle()))))}
    except Exception:
        raise HTTPException(503,'Private validation replay data or model unavailable.')

@app.get('/replay/{row}')
def replay_row(row: int):
    try:
        return replay(load_bundle(),row)
    except ValueError:
        raise HTTPException(422,'Replay row or model values invalid.')
    except Exception:
        raise HTTPException(503,'Private validation replay data or model unavailable.')
