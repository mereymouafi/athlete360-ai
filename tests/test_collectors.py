import pytest
from src.collection.cdc_collector import validate_xpt
from src.collection.soccermon_collector import validate_zip
from src.collection.utils import checksum, write_json


def test_xpt_header(tmp_path):
    p = tmp_path / 'test.xpt'
    p.write_bytes(b'HEADER RECORD*******LIBRARY HEADER RECORD' + b' ' * 40)
    validate_xpt(p)
    p.write_text('<html>error</html>')
    with pytest.raises(ValueError):
        validate_xpt(p)


def test_zip_checksum_rejects_invalid(tmp_path):
    p = tmp_path / 'test.zip'
    p.write_bytes(b'wrong file')
    with pytest.raises(ValueError):
        validate_zip(p)


def test_json_and_checksum(tmp_path):
    p = tmp_path / 'a.json'
    write_json(p, {'value': [1]})
    assert p.exists() and len(checksum(p)) == 64
    assert not (tmp_path / 'a.json.part').exists()
