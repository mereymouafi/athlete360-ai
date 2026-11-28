"""Profile NHANES files individually; no survey inference or recoding."""
import pandas as pd
from .utils import profile_frame, key_summary

EXPECTED = ('DEMO_J', 'PAQ_J', 'BPX_J', 'BPQ_J', 'BMX_J', 'TCHOL_J', 'MCQ_J', 'SMQ_J', 'DIQ_J')


def paths(raw):
    return [raw / 'cdc' / '2017-2018' / (name + '.xpt') for name in EXPECTED]


def inspect(path):
    df = pd.read_sas(path, format='xport', encoding='latin-1')
    result = profile_frame(df)
    result['participant_key'] = key_summary(df, ['SEQN'])
    result['survey_design_columns'] = [c for c in ('WTINT2YR', 'WTMEC2YR', 'SDMVSTRA', 'SDMVPSU') if c in df]
    result['notes'] = ['Raw descriptive statistics are unweighted; not population estimates.',
                       'Survey-specific missing/refusal codes are not recoded until codebook review.']
    return result
