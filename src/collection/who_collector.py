import requests
import json
from urllib.parse import urljoin, urlparse
from .utils import RAW, metadata, write_json, log

BASE = 'https://ghoapi.azureedge.net/api'
INDICATORS = {'NCD_PAA': 'physical_inactivity', 'NCD_BMI_30A': 'adult_obesity'}
COUNTRIES = ('MAR', 'DZA', 'TUN', 'ESP', 'FRA', 'USA')


def collect(client, force=False):
    for code, label in INDICATORS.items():
        path = RAW / 'who' / f'{label}.json'
        url = f'{BASE}/{code}'
        params = {'$filter': ' or '.join(f"SpatialDim eq '{c}'" for c in COUNTRIES)}
        prepared = client.prepare_request(requests.Request('GET', url, params=params)).url
        try:
            if path.exists() and not force:
                try:
                    cached = json.loads(path.read_text(encoding='utf-8'))
                    if cached.get('value') and cached.get('indicator') == code:
                        yield metadata('WHO', prepared, path, 'cached') | {'records': len(cached['value'])}
                        continue
                except (ValueError, AttributeError):
                    pass
            records, seen = [], set()
            next_url = prepared
            while next_url:
                if next_url in seen or urlparse(next_url).scheme != 'https' or urlparse(next_url).netloc != urlparse(BASE).netloc:
                    raise ValueError('Invalid or repeated WHO pagination URL')
                seen.add(next_url)
                response = client.get(next_url, timeout=(15, 120))
                response.raise_for_status()
                page = response.json()
                if not isinstance(page.get('value'), list):
                    raise ValueError('Unexpected WHO response schema')
                records.extend(page['value'])
                link = page.get('@odata.nextLink') or page.get('odata.nextLink')
                next_url = urljoin(response.url, link) if link else None
            if not records:
                raise ValueError('WHO returned no records')
            write_json(path, {'indicator': code, 'request_url': prepared, 'value': records})
            log.info('WHO %s: %d records', label, len(records))
            yield metadata('WHO', prepared, path, 'downloaded') | {'records': len(records)}
        except Exception as exc:
            yield {'source': 'WHO', 'url': prepared, 'status': 'failed', 'error': str(exc)}
