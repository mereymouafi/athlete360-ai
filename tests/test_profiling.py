import json
import pandas as pd
from src.profiling.utils import profile_frame, json_frame, key_summary
from src.profiling import who_profiler, soccermon_profiler, cdc_profiler
from src.profiling.runner import run


def test_frame():
    df = pd.DataFrame({'a':[1.,1.,None], 'b':['x','x','y']})
    p = profile_frame(df)
    assert p['rows'] == 3 and p['duplicate_rows'] == 1
    assert p['fields']['a']['missing'] == 1
    assert key_summary(df,['a'])['duplicate_complete_keys'] == 1
    json.dumps(p, allow_nan=False)


def test_nested_json(tmp_path):
    p = tmp_path/'session.json'; p.write_text(json.dumps([{'a':[1,2]}, {'a':[1,2]}]))
    df, layout = json_frame(p)
    assert profile_frame(df)['duplicate_rows'] == 1
    assert layout['layout'] == 'list_of_objects'


def test_who(tmp_path):
    p = tmp_path/'who.json'; p.write_text(json.dumps({'value':[{'SpatialDim':'MAR','TimeDim':2022,'NumericValue':2.5}]}))
    r = who_profiler.inspect(p)
    assert r['countries'] == ['MAR'] and r['years'] == ['2022']


def test_soccermon(tmp_path):
    p = tmp_path/'fatigue.csv'; p.write_text('player_id,date,fatigue\na,2022-01-01,3\nb,2022-01-02,4\n')
    assert soccermon_profiler.inspect(p)['candidate_identifier_columns'] == ['player_id']


def test_cdc_mock(tmp_path, monkeypatch):
    monkeypatch.setattr(pd, 'read_sas', lambda *a, **k: pd.DataFrame({'SEQN':[1,2], 'WTMEC2YR':[3,4]}))
    r = cdc_profiler.inspect(tmp_path/'DEMO_J.xpt')
    assert r['participant_key']['unique_complete_keys'] == 2


def test_runner_missing(tmp_path):
    raw = tmp_path/'raw'; reports = tmp_path/'reports'
    p = raw/'who'/'physical_inactivity.json'; p.parent.mkdir(parents=True)
    p.write_text('{"value":[{"SpatialDim":"MAR","NumericValue":1}]}')
    before = p.read_bytes()
    assert run('who', raw, reports) == 1
    summary = json.loads((reports/'profiling'/'profiling_summary.json').read_text())
    assert summary['profiled'] == 1 and summary['failed'] == 1
    assert p.read_bytes() == before
