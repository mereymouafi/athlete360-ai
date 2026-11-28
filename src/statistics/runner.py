from datetime import datetime, timezone
from uuid import uuid4
import logging
from sqlalchemy import create_engine, text
from src.collection.utils import REPORTS, write_json
from src.warehouse.runner import database_url
from src.eda.runner import read_inputs, QUERIES
from .analysis import sports, cdc, who

ANALYSES={'soccermon':sports,'cdc':cdc,'who':who}
NOTES={
 'soccermon':['Exploratory athlete-cluster percentile bootstrap; teams fixed, athletes resampled within each team. Not an inference to other teams. Shared calendar shocks and informative missingness may affect intervals.','Within-athlete OLS associations treat original score as numeric; cluster resampling retains observed rows; no calendar/confounder adjustment. No causality. Prior-day load is matched by exact calendar date. Zeros preserved.'],
 'cdc':['Wilson intervals and Pearson chi-square are naive independent-binomial/sample teaching references only; NHANES complex design not accounted for. Do not use as national estimates or design-valid p-values. Known responses only.','For population inference use survey weights, strata and PSU with survey-adjusted tests.'],
 'who':['Changes between first and last available estimates of each exact series. Original endpoint bounds retained; no interval or significance test for change.']}


def run(source='all',reports=REPORTS):
    selected=list(QUERIES) if source=='all' else [source]
    now=datetime.now(timezone.utc); folder=reports/'stats'
    rid=now.strftime('%Y%m%dT%H%M%SZ')+'_'+uuid4().hex[:8]
    summary=dict(run_at_utc=now.isoformat(),source=source,status='failed',output_directory=rid,sources={})
    engine=None
    try:
        engine=create_engine(database_url(),pool_pre_ping=True,connect_args={'connect_timeout':10})
        with engine.connect().execution_options(isolation_level='REPEATABLE READ') as conn:
            with conn.begin():
                conn.execute(text('SET TRANSACTION READ ONLY'))
                data=read_inputs(conn,selected)
        for s,df in data.items():
            if df.empty: raise ValueError(f'{s}: no rows')
            tables=ANALYSES[s](df)
            out=folder/rid/s; out.mkdir(parents=True,exist_ok=False)
            for name,table in tables.items(): table.to_csv(out/f'{name}.csv',index=False,encoding='utf-8-sig')
            (out/'interpretation_notes.txt').write_text('\n'.join(NOTES[s]),encoding='utf-8')
            summary['sources'][s]=dict(input_rows=len(df),files=sorted(p.name for p in out.iterdir()),notes=NOTES[s])
            logging.info('%s: %d rows analyzed',s,len(df))
        summary['status']='completed'
        print(f'Statistics completed. Reports: reports/stats/{rid}')
    except Exception as exc:
        summary['error']=str(exc) if isinstance(exc,(ValueError,KeyError)) else f'{type(exc).__name__}: statistics operation failed; check database and output configuration'
        logging.error('Statistics failed: %s',summary['error'])
    finally:
        if engine is not None: engine.dispose()
        write_json(folder/'stats_summary.json',summary)
    return int(summary['status']!='completed')
