import logging
from datetime import datetime, timezone
from uuid import uuid4
import pandas as pd
from sqlalchemy import create_engine, text
from src.collection.utils import REPORTS, write_json, checksum
from src.warehouse.runner import database_url
from .build import METRICS, META, TARGET, build, chronological_split

QUERY = 'SELECT date, athlete_id, team, '+', '.join(METRICS)+' FROM sports.athlete_daily'
NOTES = [
    'Predict recorded fatigue score on calendar day t+1 using information through end of day t; day-level data do not establish actual submission/availability times.',
    'Missing labels excluded, never imputed; missing features retained. Fit imputation, scaling and feature selection on training only in Colab.',
    'Calendar splits share athletes; evaluates later dates for the monitored cohort, not unseen athletes. Historical features may cross earlier split boundaries.',
    'Daily-load zeros retained as stored; not assumed rest days. Source training aggregates, event data and nested sessions excluded because availability/definitions are not verified.',
    'Athlete identifiers, team and dates are metadata, not model inputs. Outputs include pseudonymous athlete records: keep private and check dataset usage terms before external transfer.',
    'Evaluation limited to days with observed next-day fatigue; missingness may bias results. No clinical or injury-risk claim.'
]


def generate(df, output):
    frame, specs = build(df)
    splits, boundaries = chronological_split(frame)
    output.mkdir(parents=True, exist_ok=False)
    columns = [*META, TARGET, *specs]
    details = {}
    for name, part in splits.items():
        path=output/f'{name}.csv'
        part[columns].sort_values(['target_date','athlete_id']).to_csv(path,index=False)
        details[name] = {'rows':len(part), 'athletes':int(part.athlete_id.nunique()),
                         'target_date_min':part.target_date.min().date().isoformat(),
                         'target_date_max':part.target_date.max().date().isoformat(),
                         'target_counts':{str(int(k)):int(v) for k,v in part[TARGET].value_counts().sort_index().items()},
                         'team_counts':{str(k):int(v) for k,v in part.team.value_counts().items()},
                         'file':path.name,'sha256':checksum(path)}
    train=splits['train']
    missing=pd.DataFrame([{'feature':m,'train_missing':int(train[m].isna().sum()), 'train_missing_pct':float(train[m].isna().mean()*100), 'train_unique_non_null':int(train[m].nunique())} for m in specs])
    missing.to_csv(output/'training_feature_quality.csv',index=False)
    write_json(output/'feature_manifest.json', {'target':TARGET,'metadata_columns':META,'feature_columns':list(specs),'feature_definitions':specs,'boundaries':boundaries,'splits':details,'notes':NOTES})
    return {'input_rows':len(df),'labelled_rows':int(frame[TARGET].notna().sum()),'excluded_missing_target_or_end_of_series':int(frame[TARGET].isna().sum()),'feature_count':len(specs),'boundaries':boundaries,'splits':details,'notes':NOTES}


def run(reports=REPORTS):
    now=datetime.now(timezone.utc); folder=reports/'features'; rid=now.strftime('%Y%m%dT%H%M%SZ')+'_'+uuid4().hex[:8]
    summary={'run_at_utc':now.isoformat(),'status':'failed','output_directory':rid,'source':'soccermon'}
    engine=None
    try:
        engine=create_engine(database_url(),pool_pre_ping=True,connect_args={'connect_timeout':10})
        with engine.connect().execution_options(isolation_level='REPEATABLE READ') as conn:
            with conn.begin():
                conn.execute(text('SET TRANSACTION READ ONLY'))
                df=pd.read_sql_query(text(QUERY),conn)
        summary.update(generate(df,folder/rid))
        summary['status']='completed'
        print(f'Features completed. Reports: reports/features/{rid}')
    except Exception as exc:
        summary['error']=str(exc) if isinstance(exc,(ValueError,KeyError)) else f'{type(exc).__name__}: feature operation failed; check database and output configuration'
        logging.error('Feature engineering failed: %s',summary['error'])
    finally:
        if engine is not None: engine.dispose()
        write_json(folder/'features_summary.json',summary)
    return int(summary['status']!='completed')
