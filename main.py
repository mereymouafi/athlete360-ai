import argparse
import logging
from datetime import datetime, timezone
from src.collection import cdc_collector, who_collector, soccermon_collector
from src.collection.utils import REPORTS, session, write_json


def main():
    parser = argparse.ArgumentParser(description='Athlete360 data collection')
    parser.add_argument('--collect', action='store_true', help='Run collection')
    parser.add_argument('--source', choices=['all', 'cdc', 'who', 'soccermon'], default='all')
    parser.add_argument('--force', action='store_true', help='Refresh cached data')
    args = parser.parse_args()
    if not args.collect:
        parser.error('Use --collect to start collection')
    logging.basicConfig(level=logging.INFO, format='%(levelname)s | %(message)s')
    modules = {'soccermon': soccermon_collector, 'cdc': cdc_collector, 'who': who_collector}
    results = []
    with session() as client:
        for name, module in modules.items():
            if args.source not in ('all', name):
                continue
            try:
                for result in module.collect(client, args.force):
                    results.append(result)
                    if result['status'] == 'failed':
                        logging.error('%s: %s', name, result['error'])
            except Exception as exc:
                results.append({'source': name, 'status': 'failed', 'error': str(exc)})
                logging.error('%s: %s', name, exc)
    failed = sum(r['status'] == 'failed' for r in results)
    report = {'run_at_utc': datetime.now(timezone.utc).isoformat(), 'successful': len(results) - failed, 'failed': failed, 'files': results}
    write_json(REPORTS / 'collection_report.json', report)
    print(f'Collection finished: {len(results)-failed} successful, {failed} failed. See reports/collection_report.json')
    return int(failed > 0)


if __name__ == '__main__':
    raise SystemExit(main())
