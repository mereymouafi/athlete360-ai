import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'data' / 'raw'
REPORTS = ROOT / 'reports'
log = logging.getLogger(__name__)


def session():
    client = requests.Session()
    retry = Retry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504), allowed_methods={'GET'}, respect_retry_after_header=True)
    client.mount('https://', HTTPAdapter(max_retries=retry))
    client.headers['User-Agent'] = 'Athlete360-research-collector/1.0'
    return client


def checksum(path, algorithm='sha256'):
    h = hashlib.new(algorithm)
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.part')
    temp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding='utf-8')
    temp.replace(path)


def metadata(source, url, path, status):
    return {'source': source, 'url': url, 'path': str(path.relative_to(ROOT)), 'bytes': path.stat().st_size, 'sha256': checksum(path), 'status': status, 'checked_at_utc': datetime.now(timezone.utc).isoformat()}


def download(client, url, path, source, validate, force=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not force:
        try:
            validate(path)
            log.info('Cached: %s', path.name)
            return metadata(source, url, path, 'cached')
        except Exception:
            log.warning('Invalid cached file; downloading again: %s', path.name)
    temp = path.with_suffix(path.suffix + '.part')
    try:
        with client.get(url, stream=True, timeout=(15, 120)) as response:
            response.raise_for_status()
            with temp.open('wb') as f:
                for chunk in response.iter_content(65536):
                    if chunk:
                        f.write(chunk)
        validate(temp)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    log.info('Downloaded: %s', path.name)
    return metadata(source, url, path, 'downloaded')
