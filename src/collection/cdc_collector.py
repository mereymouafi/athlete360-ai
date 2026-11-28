from .utils import RAW, download

BASE = 'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles'
FILES = ('DEMO_J', 'PAQ_J', 'BPX_J', 'BPQ_J', 'BMX_J', 'TCHOL_J', 'MCQ_J', 'SMQ_J', 'DIQ_J')


def validate_xpt(path):
    with path.open('rb') as f:
        if not f.read(80).startswith(b'HEADER RECORD*******LIBRARY HEADER RECORD'):
            raise ValueError('Not a SAS XPORT file')


def collect(client, force=False):
    for name in FILES:
        filename = name + '.xpt'
        url = f'{BASE}/{filename}'
        try:
            yield download(client, url, RAW / 'cdc' / '2017-2018' / filename, 'CDC', validate_xpt, force)
        except Exception as exc:
            yield {'source': 'CDC', 'url': url, 'status': 'failed', 'error': str(exc)}
