import json
import logging
from datetime import datetime, timezone
from . import cdc_profiler, who_profiler, soccermon_profiler
from src.collection.utils import RAW, REPORTS, write_json

MODULES = {'soccermon': soccermon_profiler, 'cdc': cdc_profiler, 'who': who_profiler}


def run(source='all', raw=RAW, reports=REPORTS):
    destination = reports / 'profiling'
    summary = {'run_at_utc': datetime.now(timezone.utc).isoformat(), 'source': source, 'sources': {}}
    for name, module in MODULES.items():
        if source not in ('all', name):
            continue
        results = []
        for path in module.paths(raw):
            entry = {'path': path.relative_to(raw).as_posix()}
            try:
                if not path.is_file():
                    raise FileNotFoundError(str(path))
                entry.update(module.inspect(path)); entry['status'] = 'profiled'
                logging.info('%s: %s rows, %s columns', entry['path'], entry['rows'], entry['columns'])
            except Exception as exc:
                entry.update(status='failed', error=str(exc))
                logging.error('%s: %s', entry['path'], exc)
            results.append(entry)
        ok = sum(r['status'] == 'profiled' for r in results)
        # Strict JSON: surface invalid numeric serialization instead of writing NaN.
        payload = {'source': name, 'profiled': ok, 'failed': len(results)-ok, 'files': results}
        json.dumps(payload, allow_nan=False)
        write_json(destination / f'{name}_profile.json', payload)
        summary['sources'][name] = {'profiled': ok, 'failed': len(results)-ok,
                                     'report': f'{name}_profile.json'}
    summary['profiled'] = sum(x['profiled'] for x in summary['sources'].values())
    summary['failed'] = sum(x['failed'] for x in summary['sources'].values())
    write_json(destination / 'profiling_summary.json', summary)
    print(f"Profiling finished: {summary['profiled']} profiled, {summary['failed']} failed. See reports/profiling/profiling_summary.json")
    return int(summary['failed'] > 0)
