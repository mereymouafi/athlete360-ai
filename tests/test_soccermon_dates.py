import pandas as pd
import pytest
from src.cleaning.soccermon_cleaner import dates, reshape


def test_real_format_full_calendar():
    expected = pd.date_range('2020-01-01', '2021-12-31', freq='D')
    raw = pd.Series(expected.strftime('%d.%m.%Y'))
    result = dates(raw, daily=True)
    assert len(result) == 731
    assert result.tolist() == expected.tolist()
    assert result.iloc[1] == pd.Timestamp('2020-01-02')
    assert pd.Timestamp('2020-02-29') in result.values


def test_dotted_reshape_preserves_missing():
    df = pd.DataFrame({'Fatigue Data':['01.01.2020','02.01.2020'], 'TeamA-a':[3,None]})
    result = reshape(df,'Fatigue Data','fatigue')
    assert result.date.tolist() == [pd.Timestamp('2020-01-01'),pd.Timestamp('2020-01-02')]
    assert result.fatigue.isna().sum() == 1


@pytest.mark.parametrize('values', [
    ['31.02.2020'], ['01.01.2020','01.01.2020'],
    ['01.01.2020','03.01.2020'], ['01.01.2020','2020-01-02'],
    ['01.01.2020',None], ['01/02/2020']
])
def test_reject_invalid_daily_dates(values):
    with pytest.raises(ValueError):
        dates(pd.Series(values),daily=True)
