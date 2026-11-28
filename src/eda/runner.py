import logging
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import create_engine, text
import pandas as pd
from src.collection.utils import REPORTS, write_json
from src.warehouse.runner import database_url
from .analysis import SPORT, HEALTH, HISTORY, sports_tables, health_tables, who_tables
from .charts import sports_charts, health_charts, who_charts

QUERIES={
 'soccermon':'SELECT date, athlete_id, team, '+', '.join(SPORT)+' FROM sports.athlete_daily ORDER BY date, athlete_id',
 'cdc':'SELECT "SEQN", '+', '.join(HEALTH+HISTORY)+' FROM health.participants',
 'who':'SELECT * FROM public_health.fact_prevalence'
}
ANALYSES={'soccermon':(sports_tables,sports_charts),'cdc':(health_tables,health_charts),'who':(who_tables,who_charts)}
NOTES={
 'soccermon':['All athlete-day slots retained; missing scores not imputed.','Pooled correlations are descriptive; repeated measurements are not independent.','Training zeros retained as stored; fatigue score direction not inferred.'],
 'cdc':['Adult subset age >=20; all results unweighted sample descriptions, not US population prevalence.','Binary condition denominators include only known responses.','BP means are exploratory available-reading means. No disease prediction.'],
 'who':['Aggregate estimates, exact dimensions retained; no pooling across dimensions.','Original uncertainty bounds preserved; no new intervals estimated.']}


def read_inputs(conn,selected):
    return {s:pd.read_sql_query(text(QUERIES[s]),conn) for s in selected}


def generate(source,df,folder):
    analyze,chart=ANALYSES[source]
    tables=analyze(df)
    folder.mkdir(parents=True,exist_ok=False)
    for name,table in tables.items():
        table.to_csv(folder/f'{name}.csv',index=name in ('spearman_correlations','pairwise_counts'),encoding='utf-8-sig')
    chart(tables,folder)
    return {'input_rows':len(df),'files':sorted(p.name for p in folder.iterdir()),'notes':NOTES[source]}


def run(source='all', reports=REPORTS):
    selected=list(QUERIES) if source=='all' else [source]
    now=datetime.now(timezone.utc)
    folder=reports/'eda'; run_id=now.strftime('%Y%m%dT%H%M%SZ')+'_'+uuid4().hex[:8]
    output=folder/run_id
    summary={'run_at_utc':now.isoformat(),'source':source,'status':'failed','output_directory':run_id,'sources':{}}
    engine=None
    try:
        engine=create_engine(database_url(),pool_pre_ping=True,connect_args={'connect_timeout':10})
        # Consistent read-only snapshot across all selected sources.
        with engine.connect().execution_options(isolation_level='REPEATABLE READ') as conn:
            with conn.begin():
                conn.execute(text('SET TRANSACTION READ ONLY'))
                data=read_inputs(conn,selected)
        for s,df in data.items():
            if df.empty: raise ValueError(f'{s}: no rows')
            summary['sources'][s]=generate(s,df,output/s)
            logging.info('%s: %d rows analyzed',s,len(df))
        summary['status']='completed'
        print(f'EDA completed. Reports: reports/eda/{run_id}')
    except Exception as exc:
        summary['error']=str(exc) if isinstance(exc, (ValueError,KeyError,FileNotFoundError)) else f'{type(exc).__name__}: EDA operation failed; check database and output configuration'
        logging.error('EDA failed: %s',summary['error'])
    finally:
        if engine is not None: engine.dispose()
        write_json(folder/'eda_summary.json',summary)
    return int(summary['status']!='completed')
