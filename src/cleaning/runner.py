import logging
from datetime import datetime, timezone
from src.collection.utils import RAW, REPORTS, ROOT, write_json
from . import soccermon_cleaner, cdc_cleaner, who_cleaner
from .utils import write_parquet, describe

MODULES={'soccermon':soccermon_cleaner,'cdc':cdc_cleaner,'who':who_cleaner}


def run(source='all',raw=RAW,reports=REPORTS,processed=ROOT/'data/processed'):
    dest=reports/'cleaning'
    summary={'run_at_utc':datetime.now(timezone.utc).isoformat(),'source':source,'sources':{}}
    for name,module in MODULES.items():
        if source not in ('all',name): continue
        try:
            tables,details=module.clean(raw)
            outputs={}
            for table,df in tables.items():
                path=processed/name/f'{table}.parquet'
                write_parquet(df,path)
                outputs[table]={'path':str(path.relative_to(processed)),**describe(df)}
                logging.info('%s/%s: %s rows',name,table,len(df))
            result={'status':'cleaned','outputs':outputs,**details}
        except Exception as exc:
            logging.exception('Cleaning failed for %s',name)
            result={'status':'failed','error':str(exc),'note':'Do not use older or partial outputs for this failed source.'}
        write_json(dest/f'{name}_cleaning.json',result)
        summary['sources'][name]={'status':result['status'],'report':f'{name}_cleaning.json',**({'error':result['error']} if 'error' in result else {'outputs':{k:v['rows'] for k,v in result['outputs'].items()}})}
    summary['cleaned']=sum(x['status']=='cleaned' for x in summary['sources'].values())
    summary['failed']=len(summary['sources'])-summary['cleaned']
    write_json(dest/'cleaning_summary.json',summary)
    print(f"Cleaning finished: {summary['cleaned']} sources cleaned, {summary['failed']} failed. See reports/cleaning/cleaning_summary.json")
    return int(summary['failed']>0)
