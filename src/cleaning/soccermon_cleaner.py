import json
import re
import pandas as pd
from .utils import numeric, require_key, require_columns, describe

WELLNESS = {'fatigue':'Fatigue Data','mood':'Mood Data','readiness':'Readiness Data',
            'sleep_duration':'SleepDurH Data','sleep_quality':'SleepQuality Data',
            'soreness':'Soreness Data','stress':'Date'}
LOAD = ('acwr','atl','ctl28','ctl42','daily_load','monotony','strain','weekly_load')
PLAYER = re.compile(r'^Team[AB]-.+$')


def dates(series, daily=False):
    if daily:
        # SoccerMon daily CSVs use DD.MM.YYYY. Also accept ISO dates for
        # normalized inputs. Never infer the meaning of ambiguous day/month.
        text = series.astype('string').str.strip()
        formats = [(r'\d{2}\.\d{2}\.\d{4}', '%d.%m.%Y'),
                   (r'\d{4}-\d{2}-\d{2}', '%Y-%m-%d')]
        for pattern, fmt in formats:
            if len(text) and text.str.fullmatch(pattern).fillna(False).all():
                parsed = pd.to_datetime(text, format=fmt, errors='coerce')
                if (not parsed.isna().any() and parsed.is_unique and
                    (parsed.max()-parsed.min()).days == len(parsed)-1):
                    return parsed
                raise ValueError(f'Invalid, duplicate or non-consecutive dates in {series.name}')
        raise ValueError(f'Unsupported or mixed daily date format in {series.name}; expected DD.MM.YYYY or YYYY-MM-DD')
    # For non-daily input, reject ambiguity rather than guessing.
    candidates = []
    for dayfirst in (False, True):
        parsed = pd.to_datetime(series, format='mixed', dayfirst=dayfirst, errors='coerce', utc=True)
        if not parsed.isna().any() and not any(parsed.equals(p) for p in candidates):
            candidates.append(parsed)
    if len(candidates) != 1:
        raise ValueError(f'Invalid or ambiguous dates in {series.name}; inspect raw date format')
    return candidates[0]


def reshape(df, date_column, metric):
    require_columns(df,[date_column])
    players = [c for c in df if c != date_column]
    if not players or any(not PLAYER.fullmatch(c) for c in players):
        raise ValueError(f'Unexpected athlete columns in {metric}')
    df = df.rename(columns={date_column:'date'}).copy()
    df['date'] = dates(df['date'], daily=True)
    require_key(df,['date'])
    out = df.melt(id_vars='date',var_name='athlete_id',value_name=metric)
    out[metric] = numeric(out[metric])
    require_key(out,['date','athlete_id'])
    return out


def clean(raw):
    root = raw / 'soccermon/extracted/subjective'
    daily = None
    audits = []
    for folder, mapping in [('wellness', WELLNESS), ('training-load',dict.fromkeys(LOAD,'Date'))]:
        for metric, date_col in mapping.items():
            path = root / folder / f'{metric}.csv'
            df = pd.read_csv(path)
            if date_col not in df and 'Date' in df:
                date_col = 'Date'
            long = reshape(df,date_col,metric)
            audits.append({'input':path.name,'before':describe(df),'after':describe(long)})
            daily = long if daily is None else daily.merge(long,on=['date','athlete_id'],how='outer',validate='one_to_one')
    daily.insert(2,'team',daily['athlete_id'].str.split('-',n=1).str[0])
    require_key(daily,['date','athlete_id'])
    daily = daily.sort_values(['athlete_id','date']).reset_index(drop=True)
    # Preserve recorded values. Flag surprising values instead of clipping.
    flags = {}
    for metric in (*WELLNESS,*LOAD):
        s = daily[metric]
        flags[metric] = {'negative':int((s<0).sum()), 'zeros':int((s==0).sum()),
                         'missing':int(s.isna().sum())}
    for metric in WELLNESS:
        lo,hi = (0,24) if metric=='sleep_duration' else (1,10) if metric=='readiness' else (1,5)
        flags[metric]['outside_provisional_range'] = int((daily[metric].notna() & ~daily[metric].between(lo,hi)).sum())
    tables = {'athlete_daily':daily}
    for folder in ('game-performance','illness','injury'):
        df = pd.read_csv(root / folder / f'{folder}.csv')
        require_columns(df,['player_name','timestamp'])
        before = describe(df)
        df['possible_exact_duplicate'] = df.duplicated(keep=False)
        # Preserve original timestamps; event date convention requires raw inspection.
        df['athlete_id'] = df['player_name'].astype('string')
        df['athlete_id_matches_daily'] = df['athlete_id'].isin(daily['athlete_id'])
        tables[folder.replace('-','_')] = df
        audits.append({'input':folder+'.csv','before':before,'after':describe(df),
                       'duplicate_group_rows':int(df['possible_exact_duplicate'].sum())})
    sessions = json.loads((root/'training-load/session.json').read_text(encoding='utf-8-sig'))
    if not isinstance(sessions,dict) or not all(PLAYER.fullmatch(k) for k in sessions):
        raise ValueError('Unexpected session JSON structure')
    tables['session_payloads'] = pd.DataFrame([{'athlete_id':k,'session_payload_json':json.dumps(v,ensure_ascii=False)} for k,v in sessions.items()])
    require_key(tables['session_payloads'],['athlete_id'])
    return tables, {'inputs':audits,'daily_checks':flags,'notes':[
        'Missing wellness observations retained; training zeros retained without assuming rest days.',
        'Event duplicates flagged, not removed; no event-to-day join yet.',
        'Session payloads preserved per athlete; nested session-level parsing deferred.',
        'Training aggregates are not certified causal features; check their time windows before ML.']}
