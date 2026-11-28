import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text, types, URL
from src.collection.utils import ROOT, REPORTS, write_json
from src.cleaning.utils import require_columns, require_key
from .model import SCHEMAS, TABLES, VIEWS


def prepare(df, spec):
    df = df.copy()
    require_columns(df, spec.required)
    if spec.event:
        df.insert(0, 'source_row_id', range(1,len(df)+1))
    if 'date' in spec.key:
        dates = pd.to_datetime(df['date'], errors='raise')
        if dates.isna().any() or (dates != dates.dt.normalize()).any():
            raise ValueError('Expected non-null daily dates at midnight')
        df['date'] = dates.dt.date
    require_key(df, list(spec.key))
    if 'record_id' in spec.required:
        require_key(df, ['record_id'])
        if df[['prevalence','lower_bound','upper_bound']].isna().any().any():
            raise ValueError('Missing WHO estimate or uncertainty bounds')
        if not (df.lower_bound.between(0,100) & df.upper_bound.between(0,100) & (df.lower_bound<=df.prevalence) & (df.prevalence<=df.upper_bound)).all():
            raise ValueError('Invalid WHO bounds')
    if 'team' in spec.required:
        if df.team.isna().any() or not df.team.isin(['TeamA','TeamB']).all() or not df.team.eq(df.athlete_id.str.split('-',n=1).str[0]).all():
            raise ValueError('Athlete/team mismatch')
    return df


def sql_types(df):
    result = {}
    for c in df:
        dtype = df[c].dtype
        if c == 'date': result[c] = types.Date()
        elif pd.api.types.is_bool_dtype(dtype): result[c] = types.Boolean()
        elif pd.api.types.is_integer_dtype(dtype): result[c] = types.BigInteger()
        elif pd.api.types.is_numeric_dtype(dtype): result[c] = types.Float(precision=53)
        elif pd.api.types.is_datetime64_any_dtype(dtype): result[c] = types.DateTime(timezone=getattr(dtype,'tz',None) is not None)
        else: result[c] = types.Text()
    return result


def load_inputs(source, processed, reports):
    report = json.loads((reports/'cleaning'/f'{source}_cleaning.json').read_text(encoding='utf-8'))
    if report.get('status') != 'cleaned':
        raise ValueError(f'{source}: latest cleaning report is not successful')
    if set(report['outputs']) != set(TABLES[source]):
        raise ValueError(f'{source}: unexpected cleaning output set')
    result = {}
    for name,spec in TABLES[source].items():
        df = pd.read_parquet(processed/source/f'{name}.parquet')
        if len(df) != report['outputs'][name]['rows']:
            raise ValueError(f'{source}/{name}: count differs from cleaning report')
        result[name] = prepare(df,spec)
    return result


def database_url():
    password = os.environ.get('ATHLETE360_DB_PASSWORD')
    if not password:
        raise ValueError('Set ATHLETE360_DB_PASSWORD in the current PowerShell terminal')
    return URL.create('postgresql+psycopg', username='athlete360', password=password,
                      host='127.0.0.1', port=55432, database='athlete360')


def publish(conn, source, tables):
    schema = SCHEMAS[source]
    # All identifiers come from fixed application-owned contracts, not user input.
    q = conn.dialect.identifier_preparer.quote
    conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS {schema}'))
    for view in reversed(VIEWS[source]):
        conn.execute(text(f'DROP VIEW IF EXISTS {schema}.{view}'))
    for name,df in tables.items():
        conn.execute(text(f'DROP TABLE IF EXISTS {schema}.{name}'))
        df.to_sql(name, conn, schema=schema, index=False, if_exists='fail', dtype=sql_types(df), chunksize=1000)
        pk = ', '.join(q(c) for c in TABLES[source][name].key)
        conn.execute(text(f'ALTER TABLE {schema}.{name} ADD PRIMARY KEY ({pk})'))
        if source=='who':
            conn.execute(text(f'ALTER TABLE {schema}.{name} ADD UNIQUE (record_id), ADD CHECK (0 <= lower_bound AND lower_bound <= prevalence AND prevalence <= upper_bound AND upper_bound <= 100)'))
        if name=='athlete_daily':
            conn.execute(text(f'CREATE INDEX ON {schema}.{name} (athlete_id, date)'))
        actual=conn.execute(text(f'SELECT COUNT(*) FROM {schema}.{name}')).scalar_one()
        if actual != len(df): raise ValueError(f'Count mismatch {schema}.{name}')
        logging.info('%s.%s: %s rows verified (pending commit)',schema,name,actual)
    for name,query in VIEWS[source].items():
        conn.execute(text(f'CREATE VIEW {schema}.{name} AS {query}'))
    return {'schema':schema,'tables':{n:len(d) for n,d in tables.items()},'views':list(VIEWS[source])}


def run(source='all', processed=ROOT/'data/processed', reports=REPORTS):
    selected=list(TABLES) if source=='all' else [source]
    summary={'run_at_utc':datetime.now(timezone.utc).isoformat(),'source':source,'status':'failed','sources':{}}
    engine=None
    try:
        data={s:load_inputs(s,processed,reports) for s in selected}
        engine=create_engine(database_url(), pool_pre_ping=True, connect_args={'connect_timeout':10})
        with engine.begin() as conn:
            # Serialize concurrent warehouse loads; released at transaction end.
            conn.execute(text('SELECT pg_advisory_xact_lock(3602026)'))
            results={s:publish(conn,s,data[s]) for s in selected}
        summary.update(status='loaded',sources=results)
        print('Warehouse committed successfully. See reports/warehouse/warehouse_summary.json')
    except Exception as exc:
        # Avoid displaying SQL parameter values or credentials in reports/logs.
        if isinstance(exc, (ValueError, FileNotFoundError, ImportError)):
            message=str(exc)
        else:
            message=f'{type(exc).__name__}: database or input operation failed; check Docker status and database configuration'
        summary['error']=message
        logging.error('Warehouse failed: %s',message)
    finally:
        if engine is not None: engine.dispose()
        write_json(reports/'warehouse/warehouse_summary.json',summary)
    return int(summary['status']!='loaded')
