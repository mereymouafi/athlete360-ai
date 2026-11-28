import zipfile
from .utils import RAW, checksum, download

URL = 'https://zenodo.org/records/10033832/files/subjective.zip?download=1'
MD5 = 'a3e86aeca611f77c9331a535eae00bf7'


def validate_zip(path):
    if checksum(path, 'md5') != MD5:
        raise ValueError('SoccerMon checksum does not match Zenodo')
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError('Corrupt archive')


def collect(client, force=False):
    path = RAW / 'soccermon' / 'subjective.zip'
    result = download(client, URL, path, 'SoccerMon', validate_zip, force)
    dest = path.parent / 'extracted'
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path) as archive:
        for item in archive.infolist():
            if not (dest / item.filename).resolve().is_relative_to(dest.resolve()):
                raise ValueError('Unsafe ZIP path')
        archive.extractall(dest)
        result['archive_files'] = sum(not i.is_dir() for i in archive.infolist())
    yield result
